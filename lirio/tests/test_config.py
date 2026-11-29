import pytest

from lirio.config import Config, criar_modelo


def test_chave_com_espaco_ou_aspas_e_limpa(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", '  "gsk_teste123"  \n')
    modelo = criar_modelo(Config())
    assert modelo.groq_api_key.get_secret_value() == "gsk_teste123"


def test_sem_chave_da_erro_claro(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "   ")
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        criar_modelo(Config())


def test_raciocinio_e_repassado_ao_modelo(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_teste")
    assert criar_modelo(Config(raciocinio="high")).reasoning_effort == "high"
    assert criar_modelo(Config(raciocinio="")).reasoning_effort is None
