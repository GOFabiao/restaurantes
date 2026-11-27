# Atualizar a partir do Google Maps

A lista no Google Maps e o `dados.json` são cópias independentes: nada sincroniza
sozinho. Isto é o procedimento para trazer o que foi acrescentado no Maps.

O Google não tem API pública para listas guardadas, e o Takeout da secção
**Guardados** é a via oficial mas manual. O caminho abaixo é mais rápido e não
depende do Takeout.

## A lista

Lista partilhada "Restaurantes", de Gonçalo Fabião:

    https://maps.app.goo.gl/QGaBf5nBJCftAE2x5

Redireciona para um endereço `google.com/maps/@/data=...` com o id da lista.

## Porque não basta descarregar a página

O HTML não traz os restaurantes — a página desenha-os com JavaScript. Um
`curl` ou equivalente devolve só "Enable JavaScript to see Google Maps".
É preciso um browser a sério.

## Onde estão os dados, dentro da página

Em dois sítios, e são precisos os dois: nenhum traz a lista toda.

**1. O pedido de rede** `https://www.google.com/search?tbm=map&...`
Traz os primeiros 20, com morada completa, coordenadas e place id.
Dentro do payload, cada local aparece como:

    [null,null,<lat>,<lon>], "0x<hex>:0x<hex>", "<nome>"

Procurar essa adjacência numa travessia recursiva do JSON (tirar primeiro o
prefixo `)]}'`).

**2. `window.APP_INITIALIZATION_STATE`**
Traz 31, com coordenadas mas sem morada. Estrutura diferente:

    [null,[null,null,"",null,"",[null,null,<lat>,<lon>],[ids]],"<nome>", ...]

Em JSON.stringify do objeto, esta expressão apanha-os:

    /\[null,null,(-?\d+\.\d+),(-?\d+\.\d+)\],\[[^\[\]]*\]\],\\*"([^"\\]+)/g

A união das duas fontes deu exatamente os 35 que a lista diz ter. Conferir
sempre contra os nomes no ecrã:

    [...box.querySelectorAll('[class*="fontHeadline"]')].map(e => e.textContent.trim())

sendo `box` o painel que rola: `div.m6QErb.DxyBCb.kA9KIf.dS8AEf.XiKgde.ussYcc`
(as classes do Google mudam sem aviso — se falhar, procurar o div cujo
`scrollHeight` excede o `clientHeight`).

## Depois de extrair

Escrever um CSV com as colunas `Título,Nota,URL,Endereço`, onde o URL leva as
coordenadas no formato `.../@<lat>,<lon>,17z`, pô-lo nesta pasta e correr:

    python3 importar.py            # mostra o que faria
    python3 importar.py --gravar   # grava

O `importar.py` trata do resto: descarta repetidos por nome e por URL, deduz a
região das coordenadas, assinala o que ficar perto de uma fronteira, e **nunca
mexe no que já lá está** — notas e estados ficam intactos. Faz cópia do
`dados.json` antes de escrever.

Só acrescenta: o que for removido no Maps continua aqui.
