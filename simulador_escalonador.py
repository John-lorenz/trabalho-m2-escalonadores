from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Deque, Dict, List, Optional, Tuple


@dataclass
class Processo:
    chegada: int
    pid: str
    paginas: List[str]
    indice: int = 0
    falhas: int = 0
    termino: Optional[int] = None
    entrou: bool = False

    @property
    def finalizado(self) -> bool:
        return self.indice >= len(self.paginas)

    @property
    def pagina_atual(self) -> str:
        return self.paginas[self.indice]


@dataclass
class Quadro:
    processo: str
    pagina: str
    ultimo_uso: int


class MemoriaLRU:
    def __init__(self, capacidade: int) -> None:
        if capacidade <= 0:
            raise ValueError("A quantidade de quadros da RAM deve ser maior que zero.")
        self.capacidade = capacidade
        self.quadros: List[Quadro] = []

    def contem(self, processo: str, pagina: str) -> bool:
        return any(q.processo == processo and q.pagina == pagina for q in self.quadros)

    def tocar(self, processo: str, pagina: str, tempo: int) -> None:
        for quadro in self.quadros:
            if quadro.processo == processo and quadro.pagina == pagina:
                quadro.ultimo_uso = tempo
                return

    def carregar(self, processo: str, pagina: str, tempo: int) -> Optional[Quadro]:
        if self.contem(processo, pagina):
            self.tocar(processo, pagina, tempo)
            return None

        removido = None
        if len(self.quadros) >= self.capacidade:
            indice_lru = min(range(len(self.quadros)), key=lambda i: self.quadros[i].ultimo_uso)
            removido = self.quadros.pop(indice_lru)

        self.quadros.append(Quadro(processo=processo, pagina=pagina, ultimo_uso=tempo))
        return removido

    def estado(self) -> str:
        partes = [f"{q.processo}:p{q.pagina}" for q in self.quadros]
        while len(partes) < self.capacidade:
            partes.append("vazio")
        return "[" + " | ".join(partes) + "]"


def ler_entrada(caminho: Path) -> Tuple[int, int, int, List[Processo]]:
    linhas = [
        linha.strip()
        for linha in caminho.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.strip().startswith("#")
    ]
    if not linhas:
        raise ValueError("Arquivo de entrada vazio.")

    cabecalho = linhas[0].split()
    if len(cabecalho) != 3:
        raise ValueError("A primeira linha deve conter: quantum quadros_ram penalidade_io.")

    quantum, quadros_ram, penalidade_io = map(int, cabecalho)
    processos: List[Processo] = []

    for numero, linha in enumerate(linhas[1:], start=2):
        partes = linha.split(maxsplit=2)
        if len(partes) != 3:
            raise ValueError(f"Linha {numero} invalida. Use: chegada processo pagina1,pagina2,...")

        chegada = int(partes[0])
        pid = partes[1]
        paginas = [p.strip() for p in partes[2].replace(" ", "").split(",") if p.strip()]
        if not paginas:
            raise ValueError(f"Linha {numero} sem lista de paginas.")
        processos.append(Processo(chegada=chegada, pid=pid, paginas=paginas))

    processos.sort(key=lambda p: (p.chegada, p.pid))
    return quantum, quadros_ram, penalidade_io, processos


def simular(
    quantum: int,
    quadros_ram: int,
    penalidade_io: int,
    processos_lista: List[Processo],
) -> Tuple[List[str], Dict[str, Dict[str, int]]]:
    if quantum <= 0:
        raise ValueError("O quantum deve ser maior que zero.")
    if penalidade_io < 0:
        raise ValueError("A penalidade de I/O nao pode ser negativa.")

    processos = {p.pid: p for p in processos_lista}
    prontos: Deque[str] = deque()
    bloqueados: List[Tuple[int, str]] = []
    memoria = MemoriaLRU(quadros_ram)
    log: List[str] = []
    tempo = 0
    atual: Optional[str] = None
    uso_quantum = 0

    def todos_finalizados() -> bool:
        return all(p.finalizado and p.termino is not None for p in processos.values())

    def registrar_chegadas() -> None:
        for processo in processos_lista:
            if not processo.entrou and processo.chegada <= tempo:
                processo.entrou = True
                prontos.append(processo.pid)
                log.append(f"[Tempo {tempo}] {processo.pid} chegou e entrou na fila de prontos.")

    def liberar_bloqueados() -> None:
        nao_liberados: List[Tuple[int, str]] = []
        for desbloqueio, pid in bloqueados:
            if desbloqueio <= tempo:
                prontos.append(pid)
                log.append(f"[Tempo {tempo}] {pid} saiu da fila de bloqueados e voltou para prontos.")
            else:
                nao_liberados.append((desbloqueio, pid))
        bloqueados[:] = nao_liberados

    limite = 100000
    while not todos_finalizados():
        if tempo > limite:
            raise RuntimeError("A simulacao ultrapassou o limite de seguranca.")

        registrar_chegadas()
        liberar_bloqueados()

        if atual is None and prontos:
            atual = prontos.popleft()
            uso_quantum = 0
            log.append(f"[Tempo {tempo}] {atual} recebeu a CPU.")

        if atual is None:
            log.append(f"[Tempo {tempo}] CPU ociosa.")
            tempo += 1
            continue

        processo = processos[atual]
        pagina = processo.pagina_atual

        if not memoria.contem(processo.pid, pagina):
            processo.falhas += 1
            removido = memoria.carregar(processo.pid, pagina, tempo)
            log.append(f"[Tempo {tempo}] {processo.pid} sofreu page fault na pagina {pagina}.")
            if removido is not None:
                log.append(
                    f"[Tempo {tempo}] LRU removeu {removido.processo}:p{removido.pagina} da RAM."
                )
            log.append(
                f"[Tempo {tempo}] {processo.pid}:p{pagina} foi carregada. RAM {memoria.estado()}."
            )
            desbloqueio = tempo + penalidade_io
            bloqueados.append((desbloqueio, processo.pid))
            log.append(
                f"[Tempo {tempo}] {processo.pid} foi bloqueado ate o tempo {desbloqueio}."
            )
            atual = None
            uso_quantum = 0
            tempo += 1
            continue

        memoria.tocar(processo.pid, pagina, tempo)
        processo.indice += 1
        uso_quantum += 1
        log.append(
            f"[Tempo {tempo}] {processo.pid} acessou a pagina {pagina} com RAM hit. RAM {memoria.estado()}."
        )
        tempo += 1

        if processo.finalizado:
            processo.termino = tempo
            log.append(f"[Tempo {tempo}] {processo.pid} finalizou.")
            atual = None
            uso_quantum = 0
        elif uso_quantum >= quantum:
            prontos.append(processo.pid)
            log.append(f"[Tempo {tempo}] Quantum de {processo.pid} esgotado; processo voltou para prontos.")
            atual = None
            uso_quantum = 0

    resumo: Dict[str, Dict[str, int]] = {}
    for processo in processos_lista:
        assert processo.termino is not None
        resumo[processo.pid] = {
            "chegada": processo.chegada,
            "termino": processo.termino,
            "retorno": processo.termino - processo.chegada,
            "page_faults": processo.falhas,
        }

    return log, resumo


def imprimir_relatorio(
    origem: Path,
    quantum: int,
    quadros_ram: int,
    penalidade_io: int,
    processos: List[Processo],
    log: List[str],
    resumo: Dict[str, Dict[str, int]],
) -> None:
    print("SIMULADOR ROUND ROBIN + PAGINACAO SOB DEMANDA + LRU")
    print(f"Arquivo: {origem}")
    print(f"Quantum: {quantum}")
    print(f"Quadros da RAM: {quadros_ram}")
    print(f"Penalidade de I/O: {penalidade_io}")
    print()
    print("Processos:")
    for processo in processos:
        print(f"- {processo.pid}: chegada={processo.chegada}, paginas={','.join(processo.paginas)}")
    print()
    print("Log de Execucao:")
    for linha in log:
        print(linha)
    print()
    print("Resumo Final:")
    print("Processo | Chegada | Termino | Tempo de retorno | Page faults")
    for pid, dados in resumo.items():
        print(
            f"{pid:8} | {dados['chegada']:7} | {dados['termino']:7} | "
            f"{dados['retorno']:16} | {dados['page_faults']:11}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulador de Round Robin com memoria virtual paginada e LRU."
    )
    parser.add_argument(
        "entrada",
        nargs="?",
        default="arquivo_teste.txt",
        help="Arquivo de entrada no formato: quantum quadros_ram penalidade_io; depois chegada pid paginas.",
    )
    args = parser.parse_args()

    caminho = Path(args.entrada)
    quantum, quadros_ram, penalidade_io, processos = ler_entrada(caminho)
    log, resumo = simular(quantum, quadros_ram, penalidade_io, processos)
    imprimir_relatorio(caminho, quantum, quadros_ram, penalidade_io, processos, log, resumo)


if __name__ == "__main__":
    main()
