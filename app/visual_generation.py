from openai import OpenAI
import base64
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Initialize client with API key
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
def generate_scientific_diagram(prompt: str) -> Path:
    """
    Generates a detailed 2D scientific diagram based on a research query
    """

    enhanced_prompt = f"""
    Create a detailed, labeled, scientific 2D diagram.

    Topic: {prompt}

    Requirements:
    - clean educational style
    - labeled structures
    - accurate biology / science representation
    - white background
    - textbook-quality diagram
    """

    result = client.images.generate(
        model="gpt-image-1",
        prompt=enhanced_prompt,
        size="1024x1024"
    )

    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)

    output_dir = Path("data/visuals")
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = output_dir / f"diagram_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

    with open(filename, "wb") as f:
        f.write(image_bytes)

    return filename