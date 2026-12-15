from app.processing import process_text


def test_word_count():
    assert process_text("um dois três", "word_count") == "3"


def test_uppercase():
    assert process_text("TaskFlow Cluster", "uppercase") == "TASKFLOW CLUSTER"


def test_frequent_words():
    resultado = process_text("gato cão gato", "frequent_words")
    assert resultado.splitlines()[0] == "gato: 2"


def test_text_stats():
    resultado = process_text("Olá mundo\nTaskFlow", "text_stats")
    assert "Palavras: 3" in resultado
    assert "Linhas: 2" in resultado


def test_operacao_desconhecida():
    try:
        process_text("texto", "nao_existe")
    except ValueError as erro:
        assert "Operação desconhecida" in str(erro)
    else:
        raise AssertionError("Era esperado ValueError")
