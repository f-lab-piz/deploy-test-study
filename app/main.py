from fastapi import FastAPI
from contextlib import asynccontextmanager
import asyncio
from app.database import engine, Base
from app.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    print("Application started successfully")
    yield
    # Shutdown
    print("Shutting down gracefully...")
    # 진행 중인 요청이 완료될 때까지 잠시 대기
    await asyncio.sleep(0.1)

app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/")
async def root():
    # Graceful shutdown 테스트를 위한 10초 지연 (비동기)
    await asyncio.sleep(10)
    return {"message": "Hello World", "version": "1.0.0"}