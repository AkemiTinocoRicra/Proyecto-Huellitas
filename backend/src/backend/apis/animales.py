from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from backend.apis.dependencies import ConnectionDep, UserDep
from backend.schemas.huellitas import PetInput, PetOut
from backend.repositories.animales import AnimalRepository
from backend.services.animales import AnimalService
from backend.services.errors import DomainError
from backend.services.image_storage import ImageStorage

router = APIRouter(prefix="/api", tags=["animales"])


@router.get("/animales", response_model=list[PetOut])
def list_animals(connection: ConnectionDep):
    return AnimalRepository(connection).list()


@router.get("/animales/{pet_id}", response_model=PetOut)
def get_animal(pet_id: int, connection: ConnectionDep):
    pet = next(
        (p for p in AnimalRepository(connection).list() if p["id"] == pet_id), None
    )
    if not pet:
        raise DomainError("No encontramos esta mascota.", 404)
    return pet


@router.post("/animales", response_model=PetOut, status_code=201)
def publish(data: PetInput, connection: ConnectionDep, user: UserDep, request: Request):
    return AnimalService(
        connection, request.app.state.settings.uploads_directory
    ).publish(user["id"], data)


@router.get("/uploads/mascotas/{filename}")
def stored_photo(filename: str, request: Request):
    path = ImageStorage(request.app.state.settings.uploads_directory).path(filename)
    return FileResponse(path, media_type="image/jpeg", headers={
        "Cache-Control": "public, max-age=86400",
        "X-Content-Type-Options": "nosniff",
    })


@router.get("/fotos/{photo_id}")
def photo(photo_id: int, connection: ConnectionDep):
    row = AnimalRepository(connection).photo_by_id(photo_id)
    if not row:
        raise DomainError("No encontramos esta fotografía.", 404)
    if row["url"]:
        return RedirectResponse(row["url"], status_code=307)
    return Response(
        bytes(row["contenido"]),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "public, max-age=86400",
            "X-Content-Type-Options": "nosniff",
        },
    )
