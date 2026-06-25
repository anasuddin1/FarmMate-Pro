"""
FarmMate Agents System

This file defines the agent classes and the orchestrator that coordinates them.

Components:
1. DiagnosisAgent:
   - Uses the Gemini API to analyze the farmer's crop problem description.
   - Loads a local knowledge base (skills/farming_knowledge.md) to ground its responses.
   - Supports offline mock mode if no API key is provided.
2. WeatherAgent:
   - Connects to the local Weather MCP server via a stdio subprocess.
   - Invokes the `get_weather` tool on the MCP server to retrieve weather conditions.
3. Orchestrator:
   - Coordinates both agents asynchronously.
   - Combines the crop diagnosis and current weather details into a unified, actionable recommendation.
   - Supports offline mock mode synthesis based on weather patterns.
"""

import os
import sys
import asyncio
import google.generativeai as genai
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# ==========================================
# 1. Diagnosis Agent
# ==========================================
class DiagnosisAgent:
    """
    Agent responsible for diagnosing crop diseases and recommending treatments.
    It reads a local knowledge base file (skills/farming_knowledge.md) to guide
    its diagnosis and relies on Gemini for natural language understanding.
    """
    def __init__(self, knowledge_path: str = "skills/farming_knowledge.md", model_name: str = "gemini-1.5-flash"):
        self.knowledge_path = knowledge_path
        self.model_name = model_name
        
        # Load the Gemini API key from the environment
        api_key = os.getenv("GEMINI_API_KEY")
        self.mock_mode = False
        
        if not api_key or api_key == "your_gemini_api_key_here" or api_key == "mock":
            # API Key is missing or default placeholder; enable offline mock mode
            self.mock_mode = True
            self.model = None
        else:
            # Configure the Google Generative AI SDK
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel(self.model_name)

    def _load_farming_knowledge(self) -> str:
        """Helper to load crop disease guidance from a local file."""
        if not os.path.exists(self.knowledge_path):
            return "No local farming knowledge file found. Rely on general agronomy knowledge."
        try:
            with open(self.knowledge_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error loading farming knowledge: {str(e)}"

    def diagnose(self, problem_description: str) -> str:
        """
        Diagnoses a crop issue based on user description and local knowledge.
        
        Args:
            problem_description (str): Text description of crop symptoms.
            
        Returns:
            str: Markdown formatted diagnostic report.
        """
        if self.mock_mode:
            return self._diagnose_mock(problem_description)
            
        knowledge = self._load_farming_knowledge()
        
        # Build prompt using local knowledge for grounding
        prompt = f"""
You are FarmMate's DiagnosisAgent, an expert plant pathologist and agronomist.
Your goal is to identify the likely crop disease or issue based on the user's description and suggest an immediate treatment plan.

Here is your local crop health database (guidance skills):
{knowledge}

Please diagnose the following issue:
"{problem_description}"

Instructions:
1. Cross-reference the description with the local database. If it matches a pattern (symptoms, crops), highlight the match.
2. If it does not match, use your broader agronomy knowledge to diagnose.
3. Keep the tone helpful, structured, and easy for a beginner farmer to understand.
4. Separate your response into clear, readable sections:
   - **Likely Diagnosis**: Identify the crop and the disease (e.g., Tomato Late Blight).
   - **Symptoms Identified**: List the signs mentioned by the user.
   - **Actionable Treatment Plan**: Specific cures, preventative measures, or physical actions (e.g. prune leaves, copper fungicide).
"""
        response = self.model.generate_content(prompt)
        return response.text

    def _diagnose_mock(self, problem_description: str) -> str:
        """Fallback mock diagnosis when running offline without Gemini API Key."""
        desc_lower = problem_description.lower()
        if "tomato" in desc_lower and ("spot" in desc_lower or "mold" in desc_lower or "blight" in desc_lower):
            return """**Likely Diagnosis**: Tomato Late Blight (Fungal) *(Matched from local knowledge base)*

**Symptoms Identified**:
- Dark/brown spots on leaves.
- Water-soaked spots or fuzzy mold.

**Actionable Treatment Plan**:
- **Physical**: Remove and destroy infected plant parts immediately. Do not compost them.
- **Chemical**: Apply a copper-based fungicide.
- **Prevention**: Ensure good airflow, prune lower branches, and irrigate the soil directly (avoid wetting the leaves).
"""
        elif "mildew" in desc_lower or "squash" in desc_lower or "white" in desc_lower:
            return """**Likely Diagnosis**: Powdery Mildew (Fungal) *(Matched from local knowledge base)*

**Symptoms Identified**:
- White or gray powdery spots/patches on leaves and stems.

**Actionable Treatment Plan**:
- **Physical**: Prune crowded plants to improve sunlight and air circulation.
- **Chemical/Organic**: Apply sulfur-based fungicide or neem oil.
- **Home remedy**: Spray a mixture of baking soda, soap, and water as a preventative measure.
"""
        elif "wet" in desc_lower or "rot" in desc_lower or "wilt" in desc_lower:
            return """**Likely Diagnosis**: Root Rot / Overwatering Issue *(Matched from local knowledge base)*

**Symptoms Identified**:
- Wilting foliage despite wet soil.
- Stunted/yellowing growth.

**Actionable Treatment Plan**:
- **Irrigation**: **Stop watering immediately** and let the soil dry out completely.
- **Soil**: Improve soil drainage (mix in compost or perlite).
- **Remediation**: In container crops, repot in fresh soil and trim away mushy black roots.
"""
        elif "aphid" in desc_lower or "bug" in desc_lower or "insect" in desc_lower or "pest" in desc_lower:
            return """**Likely Diagnosis**: Aphid Infestation (Pest) *(Matched from local knowledge base)*

**Symptoms Identified**:
- Clusters of tiny insects.
- Honeydew residue or curled leaves.

**Actionable Treatment Plan**:
- **Physical**: Spray the pests off using a strong stream of water from a hose.
- **Organic**: Apply insecticidal soap or neem oil spray.
- **Biological**: Introduce beneficial predators (e.g. ladybugs).
"""
        else:
            return """**Likely Diagnosis**: General Plant Health Stress (Fungal or Nutrient Issue)

**Symptoms Identified**:
- General crop issues described.

**Actionable Treatment Plan**:
- Inspect leaf undersides for pests.
- Check soil moisture levels (too wet or too dry).
- Apply a broad-spectrum organic spray like Neem Oil as a precaution.
- Ensure crop receives at least 6 hours of sunlight daily.
"""


# ==========================================
# 2. Weather Agent
# ==========================================
class WeatherAgent:
    """
    Agent responsible for fetching current weather data.
    It communicates with the local Weather MCP server (weather_mcp.py) using the
    Model Context Protocol (MCP) over standard input/output (stdio).
    """
    def __init__(self, mcp_server_script: str = "weather_mcp.py"):
        self.mcp_server_script = mcp_server_script

    async def get_weather_for_city(self, city: str) -> str:
        """
        Spawns the Weather MCP server as a subprocess, connects via MCP client session,
        and requests the weather report for the given city.
        
        Args:
            city (str): The name of the city.
            
        Returns:
            str: Weather report string returned by the MCP tool.
        """
        # Ensure we run the server using the same Python interpreter (important inside virtual environments)
        python_executable = sys.executable
        
        # Define stdio server parameters to run our custom weather MCP server script
        server_params = StdioServerParameters(
            command=python_executable,
            args=[self.mcp_server_script]
        )
        
        try:
            # Connect to the weather MCP server using a stdio transport
            async with stdio_client(server_params) as (read_stream, write_stream):
                # Establish an MCP client session
                async with ClientSession(read_stream, write_stream) as session:
                    # Initialize communication protocol
                    await session.initialize()
                    
                    # Call the tool 'get_weather' exposed by the MCP server
                    response = await session.call_tool("get_weather", arguments={"city": city})
                    
                    if response.isError:
                        return f"Error from Weather MCP Server: {response.content}"
                    
                    # Extract the text content from the response
                    text_blocks = [block.text for block in response.content if hasattr(block, "text")]
                    return "".join(text_blocks)
                    
        except Exception as e:
            import traceback
            traceback.print_exc()
            return f"Failed to retrieve weather data via MCP: {str(e)}"


# ==========================================
# 3. Orchestrator
# ==========================================
class Orchestrator:
    """
    Coordinates the multi-agent workflow:
    1. Triggers the DiagnosisAgent (blocking/sync thread) and WeatherAgent (async subprocess) in parallel.
    2. Collects the diagnosis and weather data.
    3. Prompts Gemini (or offline rules) to synthesize both outputs into a single recommendation.
    """
    def __init__(self, diagnosis_agent: DiagnosisAgent, weather_agent: WeatherAgent, model_name: str = "gemini-1.5-flash"):
        self.diagnosis_agent = diagnosis_agent
        self.weather_agent = weather_agent
        self.model_name = model_name
        self.model = genai.GenerativeModel(self.model_name) if not self.diagnosis_agent.mock_mode else None

    async def get_unified_advice(self, problem_description: str, city: str) -> dict:
        """
        Asynchronously fetches diagnosis and weather, then combines them.
        
        Args:
            problem_description (str): Symptoms of the crop.
            city (str): City name for weather forecast.
            
        Returns:
            dict: Contains 'diagnosis', 'weather', and 'synthesis' recommendations.
        """
        # Get the running event loop to offload the synchronous diagnosis call
        loop = asyncio.get_running_loop()
        
        # 1. Run weather task asynchronously
        weather_task = asyncio.create_task(self.weather_agent.get_weather_for_city(city))
        
        # 2. Run diagnosis concurrently in a separate thread
        diagnosis_future = loop.run_in_executor(None, self.diagnosis_agent.diagnose, problem_description)
        
        # Wait for both tasks to complete concurrently
        weather_info, diagnosis_info = await asyncio.gather(weather_task, diagnosis_future)
        
        # 3. Check for offline mock mode fallback
        if self.diagnosis_agent.mock_mode:
            results = self._synthesize_mock(diagnosis_info, weather_info)
            return {
                "diagnosis": diagnosis_info,
                "weather": weather_info,
                "synthesis": results
            }
            
        # Prompt Gemini to synthesize the results
        synthesis_prompt = f"""
You are FarmMate's Orchestrator, an intelligent AI farming consultant.
Your job is to synthesize a plant diagnosis report and local weather conditions into a unified, actionable recommendation for a farmer.

---
DIAGNOSIS REPORT:
{diagnosis_info}

---
LOCAL WEATHER CONDITIONS:
{weather_info}
---

Please synthesize these inputs into a final, unified advice block for the farmer.
In your synthesis, you MUST explicitly discuss how the current weather affects the treatment timeline and actions.
For example:
- If heavy rain or high winds are occurring or forecasted, advise against spraying fungicides or liquid remedies immediately (they'll wash off or drift). Suggest physical actions first.
- If it is hot and sunny, warn that spraying oils (like neem oil) during mid-day can burn leaves. Suggest evening application.
- Recommend optimal watering times and schedules (irrigation timing) based on the weather conditions and the crop's condition (e.g. if the soil is already soggy and rain is expected, warn against any watering).

Structure the synthesized advice clearly:
1. **Weather-Aware Action Plan**: Bullet points detailing exactly when to apply treatments, taking the current weather into account.
2. **Irrigation Advisory**: Clear instructions on whether to water, how much, and when.
"""
        
        # Run synthesis call in thread executor since it's also a blocking API call
        synthesis_response = await loop.run_in_executor(
            None, 
            lambda: self.model.generate_content(synthesis_prompt)
        )
        
        return {
            "diagnosis": diagnosis_info,
            "weather": weather_info,
            "synthesis": synthesis_response.text
        }

    def _synthesize_mock(self, diagnosis: str, weather: str) -> str:
        """Synthesize advice using rule-based local logic for offline demonstration."""
        rainy = any(kw in weather.lower() for kw in ["rain", "drizzle", "shower", "thunderstorm", "snow"])
        windy = False
        
        # Parse windspeed
        try:
            for line in weather.split("\n"):
                if "Wind Speed" in line:
                    speed_val = float(line.split(":")[1].replace("km/h", "").strip())
                    if speed_val > 15:
                        windy = True
        except Exception:
            pass

        # Build weather-aware plan
        plan = ""
        irrigation = ""

        # Adjust advice based on weather combinations
        if rainy:
            plan = (
                "- ⚠️ **Delay Chemical Spraying**: It is currently raining or rain is imminent. "
                "Any liquid treatments or fungicides applied now will wash off immediately. "
                "Wait for a window of 24-48 hours of dry weather.\n"
                "- **Focus on Physical Removal**: Prune infected leaves immediately. "
                "High humidity helps fungi spread, so increasing airflow by clearing leaves is critical."
            )
            irrigation = (
                "- 🛑 **Stop Watering**: Do not run irrigation. "
                "With rain occurring or forecasted, additional watering will lead to waterlogging and "
                "severely aggravate root rot or fungal propagation in the soil."
            )
        elif windy:
            plan = (
                "- ⚠️ **Avoid Spraying in Wind**: Wind speed is high, which will cause spray drift. "
                "Wait for the wind to drop (below 10 km/h) before spraying any neem oil or fungicide.\n"
                "- **Structural Inspection**: Check plants for wind damage and ensure they are staked."
            )
            irrigation = (
                "- 💧 **Monitor Soil Moisture**: High wind speeds accelerate evaporation. "
                "Check the soil and water normally in the early morning if the top inch is dry."
            )
        else:
            # Clear or neutral weather
            plan = (
                "- ✅ **Apply Treatment Now**: The weather is clear and calm. "
                "Apply the recommended treatments (fungicide or neem oil). "
                "Do this in the early morning or late evening to prevent solar leaf burn.\n"
                "- **Pruning**: Trim affected leaves first, then spray remaining healthy foliage."
            )
            irrigation = (
                "- 📅 **Routine Watering**: Water the plants in the early morning. "
                "Maintain standard watering since no precipitation is expected."
            )

        # Highlight root rot specifically
        if "Root Rot" in diagnosis:
            irrigation += "\n- ⚠️ **Critical**: Since Root Rot is diagnosed, let the soil dry out completely regardless of weather."

        synthesis = f"""### 🌦️ Weather-Aware Action Plan
{plan}

### 💧 Irrigation Advisory
{irrigation}

*(Offline Demo Mode: Recommendation generated locally using rule-based synthesis)*"""
        return synthesis
