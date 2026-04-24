"""Descoberta automatica do servidor Firebird na rede e caminho do banco.

Testa conectividade com hosts conhecidos na porta padrao do Firebird
(3050) e determina o melhor caminho para o arquivo do banco de dados,
considerando se o servidor e local ou remoto.

Typical usage example::

    from utils.net_resolve import obter_config_firebird

    config = obter_config_firebird(verbose=True)
    print(config["host"], config["database"])
"""
import socket
import subprocess
from pathlib import Path

# Porta padrao do Firebird
PORTA_PADRAO = 3050

# Lista de hosts a tentar, em ordem de prioridade
HOSTS_PARA_TENTAR = [
    "192.168.0.14",      # Servidor remoto conhecido
    "localhost",         # Local
    "127.0.0.1",        # Local
]

# Caminhos comuns onde o arquivo do banco pode residir
CAMINHOS_FIREBIRD = [
    # Caminho padrão do RIAVI ERP
    "C:/RIAVI_ERPc/src/db/RIAVI.FDB",
    # Alternativas
    "C:/Firebird/data/RIAVI.FDB",
    "C:/Program Files/Firebird/Firebird_5_0/databases/RIAVI.FDB",
    "D:/RIAVI_ERPc/src/db/RIAVI.FDB",
]


def tentar_conectar(host: str, port: int = PORTA_PADRAO, timeout: float = 2.0) -> bool:
    """Testa se o servidor Firebird esta acessivel na porta informada.

    Args:
        host: Endereco do servidor a testar.
        port: Porta TCP a verificar. Padrao: 3050.
        timeout: Tempo limite em segundos para a tentativa. Padrao: 2.0.

    Returns:
        ``True`` se a conexao TCP for aceita, ``False`` caso contrario.

    Example:
        >>> tentar_conectar("192.168.0.14", 3050)  # doctest: +SKIP
        True
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def encontrar_servidor_firebird(verbose: bool = False) -> str | None:
    """Descobre qual servidor Firebird esta acessivel na rede.

    Percorre a lista de hosts conhecidos e retorna o primeiro que
    aceitar conexao na porta padrao.

    Args:
        verbose: Se ``True``, imprime progresso no terminal.

    Returns:
        Endereco do servidor encontrado (ex: ``"192.168.0.14"``) ou
        ``None`` se nenhum estiver acessivel.

    Example:
        >>> encontrar_servidor_firebird(verbose=True)  # doctest: +SKIP
        '192.168.0.14'
    """
    if verbose:
        print("[net_resolve] Procurando servidor Firebird...")

    for host in HOSTS_PARA_TENTAR:
        if verbose:
            print(f"  Testando {host}:{PORTA_PADRAO}...", end=" ")

        if tentar_conectar(host, PORTA_PADRAO):
            if verbose:
                print("✓ Encontrado!")
            return host
        else:
            if verbose:
                print("✗")

    if verbose:
        print("  Nenhum servidor Firebird encontrado")

    return None


def encontrar_caminho_banco(host: str | None = None, verbose: bool = False) -> str:
    """Determina um caminho valido para o arquivo do banco de dados.

    Para servidores locais, verifica se os diretorios pais existem.
    Para servidores remotos, retorna um caminho padrao.

    Args:
        host: Endereco do servidor. Se ``None``, assume local.
        verbose: Se ``True``, imprime progresso no terminal.

    Returns:
        Caminho para o arquivo do banco (ex: ``"C:/temp/erp.fdb"``).

    Example:
        >>> encontrar_caminho_banco(host="localhost")  # doctest: +SKIP
        'C:/RIAVI_ERPc/src/db/RIAVI.FDB'
    """
    is_remote = host and host not in ("localhost", "127.0.0.1", ".")

    if verbose:
        print(f"[net_resolve] Procurando caminho para banco (remoto={is_remote})...")

    # Se e servidor remoto, tenta caminhos comuns de Firebird
    if is_remote:
        caminhos_remoto_primeiro = [
            "C:/RIAVI_ERPc/src/db/RIAVI.FDB",
            "C:/Firebird/data/RIAVI.FDB",
            "D:/RIAVI_ERPc/src/db/RIAVI.FDB",
        ]
        if verbose:
            print(f"  Servidor remoto ({host}), tentando caminhos conhecidos")
        # Retorna o primeiro (servidor decidira se e valido)
        return caminhos_remoto_primeiro[0]

    # Se e localhost, testa se diretorios existem
    for caminho in CAMINHOS_FIREBIRD:
        path_obj = Path(caminho)
        parent = path_obj.parent

        # Se o diretorio pai existe, use este caminho
        if parent.exists():
            if verbose:
                print(f"  Local: Usando {caminho}")
            return caminho

    # Se nenhum caminho local foi encontrado, usa o padrao
    if verbose:
        print(f"  Local: Usando caminho padrão")
    return "C:/RIAVI_ERPc/src/db/RIAVI.FDB"


def obter_config_firebird(verbose: bool = False) -> dict[str, str | int]:
    """Descobre automaticamente host e caminho do banco Firebird.

    Combina a descoberta de servidor com a resolucao de caminho para
    produzir um dicionario de configuracao pronto para uso.

    Args:
        verbose: Se ``True``, imprime progresso no terminal.

    Returns:
        Dicionario com as chaves ``host``, ``port``, ``database``,
        ``user``, ``password`` e ``charset``.

    Example:
        >>> obter_config_firebird(verbose=True)  # doctest: +SKIP
        {'host': 'localhost', 'port': 3050, 'database': '...', ...}
    """
    host = encontrar_servidor_firebird(verbose=verbose)
    if not host:
        host = "localhost"  # Alternativa padrao

    database = encontrar_caminho_banco(host=host, verbose=verbose)

    return {
        "host": host,
        "port": PORTA_PADRAO,
        "database": database,
        "user": "ERP_APP",
        "password": "",
        "charset": "UTF8",
    }
