# Rappelz96 FaceandMore CreationTool – Tutorial para iniciantes

> Tradução feita pelo assistente, não revista por falantes nativos. Versão de referência: [TUTORIAL_en.md](TUTORIAL_en.md). Estado descrito: **0.66.0b1 (beta)**.

O programa cria rostos para PES 2021 / Football Life (Windows) a partir de fotografias.

> **Importante**: precisa das **suas próprias pastas de rostos PES** (rostos e penteados). Ficheiros do jogo, `Player.bin` e fotografias não estão incluídos. O programa **nunca toca na pasta do jogo**: os rostos prontos copia-os você. Faça antes uma cópia de segurança.

## 1. Instalação
1. Descarregue o pacote completo para Windows em **Releases** no GitHub e extraia **a pasta inteira** para um local com permissão de escrita (não «Program Files»).
2. Inicie `Rappelz96-FaceandMoreCreationTool.exe` ou `Start_FaceForge.bat`. Não precisa de instalar Python.
3. Para uma nova beta use uma **pasta nova**.

## 2. Primeiro arranque
Abra **Definições**; o assistente guia-o: pastas de rostos, **pasta de saída**, `Player.bin` (opcional), pacotes de rostos (quantos mais, melhores as sugestões), desempenho (CPU/GPU), idioma e tema (incl. **Cyber Blue**). A **página inicial** mostra rostos e projetos recentes, últimas exportações e um diagnóstico.

## 3. Criar um rosto a partir de uma foto
1. Página **Fotos**: arraste as fotos para a lista.
2. Introduza o **ID do jogador** (nome da pasta) e o nome.
3. Boa foto: de frente, luz uniforme, rosto grande, boca fechada. Fotos de perfil ajudam.
4. **Guias** sobre a foto: oval, linha dos olhos, eixo central, terços; a inclinação é mostrada.
5. Inicie **Criar** ou **Criar tudo**; vê o progresso e o tempo restante.
6. No fim, a lista de **avisos** (boca aberta, penteado incerto…) mostra o que ainda não corresponde à foto.
Os rostos ficam na pasta de saída (uma pasta por ID). **Carregar pasta de saída …** devolve-os à lista.

## 4. Retoque (editor)
Clique direito num rosto → retoque. Controlos de **cor** e **forma**; **antes/depois**; os valores são **sempre absolutos a partir do original** (nada se soma; tudo a zero = original). **Perfis** reutilizáveis; **Aplicar perfil à seleção …** (clique direito, vários rostos) com progresso, relatório e **Anular**. Pincel de retoque, correção automática de manchas, uniformização do tom de pele. Verifique os **olhos** depois de alterar a forma.

## 5. Janela 3D
Botão esquerdo: rodar; direito: mover; roda: zoom. Vistas (frente/esquerda/direita/cima) no canto superior direito, barra de ferramentas em baixo. A caixa de comparação mostra o estado guardado. Partes separadas (couro cabeludo, cabelo, barba). **Ajustar cabelo / barba**: pequenas correções limitadas (±5 mm, 95–105 %, ±5°). Pincel de escultura: **Guardar cópia**; o original não é substituído.

## 6. Os olhos
**Altura (X)**: positivo = **para cima**; **profundidade (Y)**: positivo = **para trás** – *confirmados no jogo*. **Distância (Z)**: em sentido oposto em cada olho – *deduzido de imagens*. Um passo de 0,005 já é bem visível; ligar, espelhar, média, anular/refazer (Ctrl+Z / Ctrl+Y), diagnóstico e janela de **vista 3D** com cinco vistas. Antes de guardar é feita uma cópia de `face.fpk`.

## 7. Estúdio de texturas
Lista de texturas, tira de miniaturas, canais RGBA/RGB/R/G/B/A em bruto (sem interpretação), controlo antes/depois, **exportar PNG** e **importar PNG numa cópia** (só do mesmo tamanho; o original fica intacto). *Confirmado no jogo: uma textura importada aparece.* A reescrita acrescenta ligeiro ruído de compressão.

## 8. Estúdio de miniface
O miniface é a imagem pequena do jogador (formação, ficha). Escolha uma foto, ajuste zoom e deslocamento e guarde `player_<ID>.dds` (256×256, DXT5); o anterior fica como `.backup`. *Formato, caminho e transparência confirmados no jogo.* Num mod: `common\render\symbol\player\<ID>.dds`.

## 9. Assets, projetos, equipas
**Assets**: explore rostos e penteados (pesquisa, categorias, filtro de cor, favoritos). **Projetos**: gravação com versões, arquivos. **Atribuir equipa …**: ID e nome escreve-os você; na exportação pode surgir uma pasta por equipa.

## 10. Exportar
Pasta ou ZIP, com uma disposição (A a D). Antes de cada exportação, a **verificação** analisa rostos danificados, texturas em falta, IDs duplicados ou inválidos e destinos existentes: os **erros** param, os **avisos** perguntam; um destino substituído fica numa pasta `.backup`. Depois **você** copia a pasta para o mod do jogo, p. ex. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, e sai e volta a abrir o ecrã do jogador.

## 11. Atualizações
**Definições → Atualizações**: procurar, instalar da web ou de um ZIP; cópia de segurança antes de instalar e restauro possível. É uma beta: guarde cópias dos rostos importantes.

## 12. Se algo correr mal
Rosto ≠ foto: leia os avisos, melhor foto, corrija no editor. Manchas: correção automática/pincel. Penteado: outra escolha em Assets. Olhos: passos pequenos + vista 3D. Exportação parada: resolva a lista da verificação. Nada muda no jogo: pasta de mod certa? ID certo? Reabra o ecrã do jogador.

## 13. O que está verificado no jogo (0.66.0b1, um rosto)
**Confirmado**: eixos dos olhos X e Y, importação de texturas, ficheiro de miniface. **Testado, não verificado no jogo**: o resto. **Ainda não**: espelhar cabelo.
