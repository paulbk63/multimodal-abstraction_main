import httpx
import asyncio

async def test_text():
    print("Testing text model (llama3)...")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post("http://localhost:11434/api/generate", json={
                "model": "llama3",
                "prompt": "Hello",
                "stream": False,
                "keep_alive": 0,
                "options": {
                    "num_ctx": 2048
                }
            })
            if res.status_code != 200:
                print(f"Text Error {res.status_code}: {res.text}")
            else:
                print("Text Generation OK")
    except Exception as e:
        print(f"Text Exception: {e}")

async def test_vision():
    print("Testing vision model (llava:7b)...")
    try:
        base64_img = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post("http://localhost:11434/api/generate", json={
                "model": "llava:7b",
                "prompt": "Describe this",
                "stream": False,
                "keep_alive": 0,
                "options": {
                    "num_ctx": 2048
                },
                "images": [base64_img]
            })
            if res.status_code != 200:
                print(f"Vision Error {res.status_code}: {res.text}")
            else:
                print("Vision Generation OK")
    except Exception as e:
        print(f"Vision Exception: {e}")
        
async def main():
    await test_text()
    await test_vision()

if __name__ == "__main__":
    asyncio.run(main())
