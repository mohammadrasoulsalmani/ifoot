from fastapi import APIRouter

from app.api.routes import stages, matches, users, predictions, payments, tournaments, dashboard, user_portal, global_routes, admin_auth

api_router = APIRouter()
api_router.include_router(admin_auth.router)
api_router.include_router(global_routes.router)
api_router.include_router(tournaments.router)
api_router.include_router(stages.router)
api_router.include_router(matches.router)
api_router.include_router(users.router)
api_router.include_router(predictions.router)
api_router.include_router(payments.router)
api_router.include_router(dashboard.router)
api_router.include_router(user_portal.router)
