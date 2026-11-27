# Restaurantes por Região

Lista pessoal de restaurantes, por regiões de Portugal, com mapa e links para o
Google Maps. Funciona como app no telemóvel.

**Abrir:** https://gofabiao.github.io/restaurantes/

## Instalar no iPhone

Abre o endereço acima no Safari → botão de partilha → **Adicionar ao ecrã
principal**. Fica com ícone próprio, abre em ecrã inteiro e, depois da primeira
visita, funciona sem rede.

## Ficheiros

    index.html              a aplicação
    dados.json              os restaurantes — é aqui que está o conteúdo
    sw.js                   cache para funcionar sem rede
    manifest.webmanifest    nome, ícone e cores da app
    icon-*.png              ícones
    importar.py             importar listas guardadas do Google Maps

## Importar do Google Maps

Exporta as listas em `takeout.google.com` → **Guardados**, larga os CSV nesta
pasta e corre:

    python3 importar.py            # mostra o que faria
    python3 importar.py --gravar   # grava

O estado vem do nome do ficheiro; a região sai das coordenadas do link. O que
ficar perto de uma fronteira é assinalado para confirmares. Não mexe no que já
lá está — só acrescenta, e faz cópia antes de gravar.
