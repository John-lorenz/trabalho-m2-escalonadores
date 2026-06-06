# Trabalho M2 - Escalonadores

Simulador de tempo discreto com **Round Robin**, paginação sob demanda e substituição de páginas **LRU**.

**Autores:** João Arthur dos Santos Lorenzoni e Lucas Francelino  
**Disciplina:** Sistemas Operacionais — UNIVALI

## Como executar

Requisito: Python 3.8+

```bash
python simulador_escalonador.py arquivo_teste.txt
```

## Formato do arquivo de entrada

A primeira linha contém: `quantum quadros_ram penalidade_io`

As linhas seguintes contêm: `chegada processo pagina1,pagina2,...`

Exemplo (`arquivo_teste.txt`):

```
3 2 4
0 P1 1,2,1
1 P2 2,3
```

## Arquivos

- `simulador_escalonador.py` — implementação do simulador
- `arquivo_teste.txt` — cenário de teste
- `relatorio_trabalho_m2_escalonadores.pdf` — relatório do trabalho
