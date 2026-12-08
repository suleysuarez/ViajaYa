"""Pruebas de imágenes Cloudinary sin llamadas al proveedor ni a Neon."""

from contextlib import contextmanager
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.clerk import administrador, usuario
from app.core.config import settings
from app.integraciones import almacenamiento_imagenes
from app.routers.programacion import router as programacion_router
from app.routers.programacion.imagenes import router
from app.services.programacion import imagenes_service as service


@pytest.fixture
def cliente_admin():
    app = FastAPI()
    app.include_router(programacion_router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    return TestClient(app)


@pytest.fixture
def cloudinary_config(monkeypatch):
    monkeypatch.setattr(settings, "cloudinary_cloud_name", "demo")
    monkeypatch.setattr(settings, "cloudinary_api_key", "public-key")
    monkeypatch.setattr(settings, "cloudinary_api_secret", "secret-not-returned")
    monkeypatch.setattr(settings, "cloudinary_carpeta", "ViajaYa")
    monkeypatch.setattr(settings, "cloudinary_modo_carpetas", "dinamico")
    monkeypatch.setattr(settings, "cloudinary_max_bytes", 2 * 1024 * 1024)



def test_sin_sesion_retorna_401():
    app = FastAPI()
    app.include_router(programacion_router)
    response = TestClient(app).post(
        "/programacion/imagenes/firma",
        json={"tipo": "destino"},
    )
    assert response.status_code == 401


def test_cliente_no_puede_generar_firma():
    app = FastAPI()
    app.include_router(programacion_router)
    app.dependency_overrides[usuario] = lambda: {"rol": "CLIENTE"}
    response = TestClient(app).post(
        "/programacion/imagenes/firma",
        json={"tipo": "destino"},
    )
    assert response.status_code == 403


def test_modo_fijo_acepta_solo_archivo_directo_en_raiz(cloudinary_config, monkeypatch):
    monkeypatch.setattr(settings, "cloudinary_modo_carpetas", "fijo")
    recurso = {
        "public_id": "ViajaYa/foto",
        "format": "jpg",
        "bytes": 100,
        "secure_url": "https://res.cloudinary.com/demo/image/upload/ViajaYa/foto.jpg",
    }
    assert service._validar_recurso(recurso, "ViajaYa/foto")[0] == "ViajaYa/foto"
    recurso["public_id"] = "ViajaYa/subcarpeta/foto"
    with pytest.raises(HTTPException):
        service._validar_recurso(recurso, "ViajaYa/subcarpeta/foto")


def test_router_exige_dependencia_de_administrador():
    assert all(
        any(dependency.call is administrador for dependency in route.dependant.dependencies)
        for route in router.routes
    )


def test_firma_admin_no_expone_secreto(cliente_admin, cloudinary_config, monkeypatch):
    firma = Mock(return_value="signed-value")
    monkeypatch.setattr(almacenamiento_imagenes.almacenamiento_imagenes, "generar_firma", firma)
    response = cliente_admin.post("/programacion/imagenes/firma", json={"tipo": "destino"})
    assert response.status_code == 200
    body = response.json()
    assert body["carpeta"] == "ViajaYa"
    assert body["parametro_carpeta"] == "asset_folder"
    assert body["firma"] == "signed-value"
    assert "secret-not-returned" not in response.text
    assert firma.call_args.args[0]["asset_folder"] == "ViajaYa"


def test_firma_rechaza_tipo_invalido(cliente_admin, cloudinary_config):
    response = cliente_admin.post("/programacion/imagenes/firma", json={"tipo": "conductor"})
    assert response.status_code == 422


@pytest.mark.parametrize(
    "recurso, mensaje",
    [
        (
            {
                "asset_folder": "ViajaYa",
                "format": "gif",
                "bytes": 100,
                "secure_url": "https://res.cloudinary.com/demo/image/upload/a.gif",
                "public_id": "a",
            },
            "Formato",
        ),
        (
            {
                "asset_folder": "ViajaYa",
                "format": "jpg",
                "bytes": 3 * 1024 * 1024,
                "secure_url": "https://res.cloudinary.com/demo/image/upload/a.jpg",
                "public_id": "a",
            },
            "2 MB",
        ),
    ],
)
def test_recurso_invalido_se_elimina(recurso, mensaje, cloudinary_config, monkeypatch):
    proveedor = almacenamiento_imagenes.almacenamiento_imagenes
    monkeypatch.setattr(proveedor, "obtener_recurso", Mock(return_value=recurso))
    eliminar = Mock()
    monkeypatch.setattr(proveedor, "eliminar_recurso", eliminar)
    with pytest.raises(HTTPException) as exc:
        service.asociar_imagen("destino", 1, "a")
    assert mensaje.lower() in str(exc.value.detail).lower()
    eliminar.assert_called_once_with("a")



def test_recurso_fuera_de_carpeta_no_se_elimina(cloudinary_config, monkeypatch):
    proveedor = almacenamiento_imagenes.almacenamiento_imagenes
    recurso = {
        "public_id": "a",
        "asset_folder": "otra",
        "format": "jpg",
        "bytes": 100,
        "secure_url": "https://res.cloudinary.com/demo/image/upload/a.jpg",
    }
    monkeypatch.setattr(proveedor, "obtener_recurso", Mock(return_value=recurso))
    eliminar = Mock()
    monkeypatch.setattr(proveedor, "eliminar_recurso", eliminar)
    with pytest.raises(HTTPException):
        service.asociar_imagen("destino", 1, "a")
    eliminar.assert_not_called()


def test_reemplazo_confirma_db_antes_de_borrar_anterior(cloudinary_config, monkeypatch):
    proveedor = almacenamiento_imagenes.almacenamiento_imagenes
    monkeypatch.setattr(
        proveedor,
        "obtener_recurso",
        Mock(return_value={
            "public_id": "nueva",
            "asset_folder": "ViajaYa",
            "format": "webp",
            "bytes": 500,
            "secure_url": "https://res.cloudinary.com/demo/image/upload/nueva.webp",
        }),
    )
    eliminar = Mock()
    monkeypatch.setattr(proveedor, "eliminar_recurso", eliminar)

    @contextmanager
    def fake_sesion():
        yield Mock()

    monkeypatch.setattr(service, "sesion", fake_sesion)
    monkeypatch.setattr(
        service.repo,
        "actualizar_imagen",
        Mock(return_value={
            "anterior_public_id": "anterior",
            "imagen_public_id": "nueva",
            "imagen_url": "https://res.cloudinary.com/demo/image/upload/nueva.webp",
        }),
    )
    resultado = service.asociar_imagen("destino", 1, "nueva")
    assert resultado["imagen_public_id"] == "nueva"
    eliminar.assert_called_once_with("anterior")


def test_recurso_dinamico_no_admite_subcarpetas(cloudinary_config):
    with pytest.raises(HTTPException):
        service._validar_recurso(
            {
                "public_id": "subcarpeta/foto",
                "asset_folder": "ViajaYa",
                "format": "jpg",
                "bytes": 100,
                "secure_url": (
                    "https://res.cloudinary.com/demo/image/upload/"
                    "subcarpeta/foto.jpg"
                ),
            },
            "subcarpeta/foto",
        )
