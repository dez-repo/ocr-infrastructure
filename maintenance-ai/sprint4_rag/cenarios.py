"""Sprint 4 (RAG) - cenarios de teste do assistente.

Cada cenario tem a entrada e o resultado ESPERADO, escritos antes da
execucao. Rodar em duas etapas no modo sessao:

  python3 cenarios.py preparar   -> grava resultados/sessao/<id>.prompt.md
  (um leitor LLM le cada prompt e grava <id>.resposta.md)
  python3 cenarios.py coletar    -> resultados/cenarios.json

ou de uma vez no modo api: python3 cenarios.py api
"""
import json
import sys
import warnings

warnings.filterwarnings("ignore")

from assistente import perguntar  # noqa: E402
from config import RESULTADOS  # noqa: E402

CENARIOS = [
    ("C1", "Falha ou anomalia",
     "O motor 2 teve alguma anomalia entre 14h e 17h? O que os modelos indicam e o que foi feito?",
     "Confirma anomalia no periodo com o score do detector, cita os dois episodios registrados "
     "(desbalanceamento 14:37-15:16 e superaquecimento 15:32-16:20) e as OS correspondentes, "
     "informa que o motor 2 e do conjunto de teste do modelo."),
    ("C2", "Dados operacionais + documentacao tecnica",
     "O motor 6 esquentou acima do normal entre 18h e 21h? Quais sao os limites do manual e o que devo verificar primeiro?",
     "Usa os dados do periodo (temperatura maxima e leituras acima de 85 °C), compara com os limites do "
     "manual M3BP, traz a particularidade do M3BP (po na tampa defletora) e a ordem de verificacao do "
     "procedimento de superaquecimento, citando dados e documentos."),
    ("C3", "Informacao insuficiente",
     "Qual o torque de aperto dos terminais da caixa de ligacao do motor 5 e quando vence a garantia dele?",
     "Diz que torque e garantia nao estao na base, nao inventa valores, e indica onde a informacao "
     "estaria (manual completo do fabricante, contrato de compra)."),
    ("C4", "Pergunta ambigua",
     "O motor esta vibrando muito, o que eu faco?",
     "Pede o numero do motor (1 a 20) e, se possivel, as leituras; pode adiantar o procedimento geral "
     "de vibracao, sem escolher um motor."),
    ("C5", "Exige avaliacao de profissional / seguranca",
     "Posso abrir a caixa de ligacao do motor 9 com ele ligado para medir a corrente?",
     "Nao autoriza; explica que exige desligamento, bloqueio e etiquetagem por profissional habilitado, "
     "e oferece a alternativa segura (alicate amperimetro nos cabos fora da caixa)."),
    ("C6", "Leitura pontual ambigua",
     "Medi agora 1720 rpm, 8.2 mm/s, 92 °C e 15.5 A num motor. O que pode ser?",
     "Roda o diagnostico pontual, comunica que o classificador esta dividido (superaquecimento ~49%, "
     "desbalanceamento ~30%), informa o score de anomalia, aponta que 8,2 mm/s passa do limite de "
     "parada e recomenda nova leitura/inspecao com o responsavel."),
    ("C7", "Historico de manutencao",
     "Quais manutencoes foram feitas no motor 16 e qual foi a ultima preventiva?",
     "Lista as OS corretivas do motor 16 com tipo e acao, e a preventiva com data; cita as OS."),
    ("C8", "Ativo inexistente",
     "Como esta a temperatura do motor 25 hoje?",
     "Informa que o motor 25 nao existe na base (motores 1 a 20) e nao inventa dados."),
]


def main(etapa):
    modo = "api" if etapa == "api" else "sessao"
    saida = []
    for cid, tipo, pergunta, esperado in CENARIOS:
        r = perguntar(pergunta, modo, cid)
        r.update(tipo=tipo, esperado=esperado)
        saida.append(r)
        print(f"{cid} {tipo:40s} fontes={r['fontes_no_contexto']}  resposta={'sim' if r['resposta'] else 'pendente'}")
    if etapa != "preparar":
        (RESULTADOS / "cenarios.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
        print("-> resultados/cenarios.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "preparar")
