from dotenv import load_dotenv

from api.src.mlb_analytics import get_mlb_game_analytics
from api.src.models.mlb_analytics import MlbAnalyticsResponse, ModelInfoResponse
from api.src.models.market_analytics import MarketAnalyticsResponse
from api.src.market_analytics import get_market_analytics
from api.src.ml_model_service import get_mlb_model_service
from api.src.models.settings import SettingsRequest, SettingsResponse
from api.src.settings import get_user_settings, update_user_settings
load_dotenv()
from fastapi import FastAPI, HTTPException, Query, Depends, Request
from datetime import timedelta
from fastapi.security import OAuth2PasswordRequestForm
from api.src.config import ACCESS_TOKEN_EXPIRE_MINUTES, API_HOST
from api.src.login import (
    authenticate_user,
    clear_failed_logins,
    create_access_token,
    get_current_user,
    get_user_by_username,
    login_retry_after,
    record_failed_login,
)
from api.src.models.auth import AuthenticatedUser, LoginResponse, RegisterRequest, RegisterResponse, User
from api.src.games import get_games_for_sport
from api.src.models.games import GamesResponse
import uvicorn
from typing import Annotated
from fastapi.middleware.cors import CORSMiddleware
from api.src.register import register_user

app = FastAPI()
__all__ = ["app"]

def configure(app):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost", "http://localhost:4200"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

@app.post("/register", response_model=RegisterResponse)
async def register(register_request: RegisterRequest):
    username = register_request.username
    user = get_user_by_username(username)
    if user:
        raise HTTPException(status_code=403, detail="User already exists")
    register_user(username, register_request.first_name, register_request.last_name, register_request.email, register_request.password)

    access_token = create_access_token(data={"sub": username}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    response = RegisterResponse(access_token=access_token)
    return response

@app.post("/login", response_model=LoginResponse)
async def login(request: Request, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    client_host = request.client.host if request.client else "unknown"
    retry_after = login_retry_after(client_host, form_data.username)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="Too many failed login attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        record_failed_login(client_host, form_data.username)
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    clear_failed_logins(client_host, form_data.username)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    response = LoginResponse(access_token=access_token)
    return response

@app.post("/settings", response_model=SettingsResponse)
async def update_settings(settings_request: SettingsRequest, current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]):
    return update_user_settings(settings_request)

@app.get("/settings", response_model=SettingsResponse)
async def get_settings(current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]):
    return get_user_settings(current_user.username)

@app.get("/users/me", response_model=User)
async def read_users_me(current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]):
    return current_user

@app.get("/nba/games", response_model=GamesResponse)
async def nba_games(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    date: str = Query(..., description="Date in YYYY-MM-DD format")
):
    return await get_games_for_sport(date, "NBA", "basketball_nba")

@app.get("/mlb/games", response_model=GamesResponse)
async def mlb_games(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    date: str = Query(..., description="Date in YYYY-MM-DD format")
):
    return await get_games_for_sport(date, "MLB", "baseball_mlb")

@app.get("/nfl/games", response_model=GamesResponse)
async def nfl_games(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    date: str = Query(..., description="Date in YYYY-MM-DD format")
):
    return await get_games_for_sport(date, "NFL", "americanfootball_nfl")

@app.get("/nhl/games", response_model=GamesResponse)
async def nhl_games(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    date: str = Query(..., description="Date in YYYY-MM-DD format")
):
    return await get_games_for_sport(date, "NHL", "icehockey_nhl")

@app.get("/analytics/nhl/game", response_model=MarketAnalyticsResponse)
async def nhl_game_analytics(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    id: str = Query(..., description="Game ID")
):
    return await get_market_analytics(id, "NHL")

@app.get("/analytics/nfl/game", response_model=MarketAnalyticsResponse)
async def nfl_game_analytics(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    id: str = Query(..., description="Game ID")
):
    return await get_market_analytics(id, "NFL")

@app.get("/analytics/nba/game", response_model=MarketAnalyticsResponse)
async def nba_game_analytics(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    id: str = Query(..., description="Game ID")
):
    return await get_market_analytics(id, "NBA")

@app.get("/analytics/mlb/game", response_model=MlbAnalyticsResponse)
async def mlb_game_analytics(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    id: str = Query(..., description="Game ID")
):
    return await get_mlb_game_analytics(id)

@app.get("/analytics/mlb/model-info", response_model=ModelInfoResponse)
async def mlb_model_info(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]
):
    """
    Get information about the current ML model being used for predictions.

    Returns model metadata including:
    - Model type and version
    - Training date
    - Performance metrics
    - Feature count
    - Load status
    """
    ml_service = get_mlb_model_service()
    model_info = ml_service.get_model_info()

    return ModelInfoResponse(**model_info)

def main():
    configure(app)
    uvicorn.run(app, host=API_HOST, port=8000)

if __name__ == "__main__":
    main()