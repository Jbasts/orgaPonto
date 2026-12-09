from app.services import senha_service


def test_hash_e_verificacao() -> None:
    h = senha_service.gerar_hash("Segura123")
    assert h != "Segura123"
    assert senha_service.verificar(h, "Segura123")
    assert not senha_service.verificar(h, "errada")
    assert not senha_service.verificar("lixo", "Segura123")
