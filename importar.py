#!/usr/bin/env python3
"""
Funde as listas guardadas do Google Maps (CSV do Takeout) no dados.json.

Nao toca nas entradas que ja la estao: so acrescenta as novas. As notas, o
estado e a regiao que ja tenhas escrito ficam como estao.

    python3 importar.py                 # ve o que faria, nao grava
    python3 importar.py --gravar        # grava
"""

import csv, json, re, sys, unicodedata, pathlib, shutil, datetime

PASTA = pathlib.Path(__file__).resolve().parent
DADOS = PASTA / "dados.json"

# ---------------------------------------------------------------- regioes
# Caixas aproximadas. Tudo o que calhar perto de uma fronteira fica marcado
# para rever, em vez de ser arrumado com falsa confianca.
MARGEM = 0.15   # graus

def regiao_de(lat, lon):
    if lat is None:
        return None, "sem coordenadas no link"
    if lon < -24.0:
        return "Açores", None
    if 32.3 < lat < 33.2 and -17.4 < lon < -16.2:
        return "Madeira", None
    if not (36.8 < lat < 42.2 and -9.6 < lon < -6.1):
        return None, f"fora de Portugal ({lat:.2f}, {lon:.2f})"

    # Na costa oeste a fronteira Algarve/Alentejo desce ate Odeceixe (~37.42);
    # no interior fica mais a norte. Sem isto, Odemira cai no Algarve.
    corte_algarve = 37.42 if lon < -8.60 else 37.55

    # continente, de sul para norte
    limites = [(corte_algarve, "Algarve", "Alentejo"),
               (39.30, "Alentejo", "Centro"),
               (40.80, "Centro",   "Norte")]
    # Lisboa e a excecao: nao e uma banda de latitude, e uma area
    if 38.40 < lat < 39.05 and -9.60 < lon < -8.75:
        perto = min(abs(lat - 38.40), abs(lat - 39.05),
                    abs(lon + 9.60),  abs(lon + 8.75))
        return "Lisboa", ("perto da fronteira de Lisboa" if perto < MARGEM else None)

    # O Alentejo nao chega a costa a norte do Tejo: a faixa litoral acima de
    # Lisboa (Oeste — Torres Vedras, Lourinha, Peniche) e Centro.
    if lat >= 39.05 and lon <= -8.80:
        return "Centro", None

    for corte, abaixo, acima in limites:
        if lat < corte:
            return abaixo, (f"perto da fronteira {abaixo}/{acima}"
                            if corte - lat < MARGEM else None)
    return "Norte", None

COORD = re.compile(r'@(-?\d+\.\d+),(-?\d+\.\d+)')
COORD_Q = re.compile(r'[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)')
COORD_LL = re.compile(r'[?&]ll=(-?\d+\.\d+),(-?\d+\.\d+)')

def coords_de(url):
    for padrao in (COORD, COORD_Q, COORD_LL):
        m = padrao.search(url or "")
        if m:
            return float(m.group(1)), float(m.group(2))
    return None, None

# ---------------------------------------------------------------- estado
ESTADOS = {"favorito": "Favorito", "favoritos": "Favorito",
           "quero ir": "Quero ir", "quero-ir": "Quero ir",
           "ja fui": "Já fui", "já fui": "Já fui",
           "visitados": "Já fui", "com estrela": "Favorito",
           "locais com estrela": "Favorito"}

def estado_de(nome_ficheiro):
    base = pathlib.Path(nome_ficheiro).stem
    return ESTADOS.get(normalizar(base), "Quero ir")

# ---------------------------------------------------------------- utilidades
def normalizar(s):
    s = unicodedata.normalize("NFKD", (s or "").strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def recolar(linha):
    """Se o URL vier sem aspas, as virgulas das coordenadas partem a coluna e o
    resto cai numa chave None. Volta a colar."""
    extra = linha.pop(None, None)
    if extra:
        ultima = [k for k in linha if k is not None]
        if ultima:
            k = ultima[-1]
            linha[k] = ",".join([linha[k] or ""] + [str(x) for x in extra])
    return linha

def coluna(linha, *nomes):
    for n in nomes:
        for k in linha:
            if normalizar(k) == normalizar(n):
                v = (linha[k] or "").strip()
                if v:
                    return v
    return ""

# ---------------------------------------------------------------- principal
def main():
    gravar = "--gravar" in sys.argv

    existentes = json.loads(DADOS.read_text(encoding="utf-8"))
    por_nome = {normalizar(x["nome"]) for x in existentes}
    por_url  = {x.get("url", "") for x in existentes if x.get("url")}

    csvs = sorted(p for p in PASTA.glob("*.csv"))
    if not csvs:
        print("Nenhum CSV na pasta."); return

    novos, repetidos, rever, vazios = [], [], [], []

    for ficheiro in csvs:
        with ficheiro.open(encoding="utf-8-sig", newline="") as fh:
            linhas = list(csv.DictReader(fh))
        if not linhas:
            vazios.append(ficheiro.name); continue

        estado = estado_de(ficheiro.name)
        for linha in linhas:
            linha = recolar(linha)
            nome = coluna(linha, "Título", "Title", "Local", "Nome")
            url  = coluna(linha, "URL", "Ligação")
            nota = coluna(linha, "Nota", "Note", "Comentário", "Comment")
            morada = coluna(linha, "Endereço", "Address")
            if not nome:
                continue
            if normalizar(nome) in por_nome or (url and url in por_url):
                repetidos.append(nome); continue

            lat, lon = coords_de(url)
            reg, aviso = regiao_de(lat, lon)

            entrada = {"nome": nome,
                       "localidade": morada,
                       "regiao": reg or "Por classificar",
                       "cozinha": "",
                       "preco": "",
                       "notas": nota,
                       "url": url,
                       "estado": estado}
            novos.append(entrada)
            por_nome.add(normalizar(nome))
            if url: por_url.add(url)
            if aviso or not reg:
                rever.append((nome, aviso or "sem região"))

    print(f"CSV lidos: {len(csvs)}")
    if vazios: print(f"  vazios (só cabeçalho): {', '.join(vazios)}")
    print(f"Já existiam: {len(repetidos)}")
    print(f"Novos: {len(novos)}")
    if novos:
        import collections
        for r, n in collections.Counter(x["regiao"] for x in novos).most_common():
            print(f"    {n:3}  {r}")
    if rever:
        print(f"\nA confirmar à mão ({len(rever)}):")
        for nome, porque in rever:
            print(f"    {nome} — {porque}")

    if not gravar:
        print("\n(ensaio: nada gravado. Corre outra vez com --gravar)")
        return
    if not novos:
        print("\nNada a acrescentar."); return

    copia = DADOS.with_suffix(".json.bak-" + datetime.date.today().isoformat())
    shutil.copy2(DADOS, copia)
    todos = existentes + novos
    DADOS.write_text(json.dumps(todos, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8")
    print(f"\nGravado: {len(existentes)} + {len(novos)} = {len(todos)}")
    print(f"Cópia do anterior em {copia.name}")

if __name__ == "__main__":
    main()
