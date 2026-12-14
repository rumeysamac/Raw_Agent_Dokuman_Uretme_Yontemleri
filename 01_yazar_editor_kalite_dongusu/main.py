import asyncio
from pipeline import generate_document
from dotenv import load_dotenv
load_dotenv()

async def main():
    topic = "RAG tabanlı kurumsal döküman arama sistemlerinde güvenlik ve erişim kontrolü (RBAC)"
    await generate_document(topic, max_retries=2)

if __name__ == "__main__":
    asyncio.run(main())