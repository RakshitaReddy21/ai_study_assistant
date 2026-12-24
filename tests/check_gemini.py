# tests/check_gemini.py

import os, asyncio, sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

from orchestrator.llm_config import get_llm

async def check():
    provider = os.getenv("LLM_PROVIDER", "groq")
    print(f"Testing provider: {provider}")
    llm = get_llm()
    response = await llm.ainvoke([HumanMessage(content="Say 'API working' and nothing else.")])
    print(response.content)

asyncio.run(check())