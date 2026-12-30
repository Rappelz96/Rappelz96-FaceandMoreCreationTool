# Rappelz96 FaceandMore CreationTool – Tutorial para iniciantes

> Tradução feita pelo assistente, não revista por falantes nativos. Versão de referência: [TUTORIAL_en.md](TUTORIAL_en.md). Estado descrito: **0.69.0 (beta)**.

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
5. Inicie **Criar** ou **Criar tudo**; vê o progresso e o tempo restante. Após o primeiro rosto concluído, o tempo restante fica mais preciso; o programa memoriza o tempo por rosto.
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

## 13. O que está verificado no jogo (0.69.0, um rosto)
**Confirmado**: eixos dos olhos X e Y, importação de texturas, ficheiro de miniface. **Testado, não verificado no jogo**: o resto. **Ainda não**: espelhar cabelo.

## 14. Novidades da versão 0.68

- **Troca de cabelo:** Passa o cabelo (e, se quiseres, a barba) de outro rosto para o teu. A cor do cabelo pode ser escolhida, também livremente com o seletor de cor. «Antes / depois» alterna a vista e as boas definições guardam-se como predefinição. Com «Levar a barba do doador» desligado, nem uma barba cheia fica.
- **Igualar a pele:** No espaço de trabalho 3D, o botão «Igualar a pele …» uniformiza o tom, o brilho e a cor em sobrancelhas e pálpebras, mostra uma pré-visualização na cabeça 3D e escreve o resultado numa cópia.
- **Ajuste automático de cabelo / barba:** O botão «Ajustar automaticamente (1 clique)» define os controlos por ti. Anular com Ctrl+Z.
- **Vista de comparação:** A foto e o rosto podem ser sobrepostos ou postos lado a lado. Mostra também, como antes / depois, o que uma alteração fez ao rosto.
- **Pele a partir de fotos:** O brilho e os tons alaranjados em sobrancelhas e pálpebras são atenuados na criação e a cor é ajustada ao resto da pele.
- **Estado das verificações:** Confirmado no jogo: brilho e cor da pele em sobrancelhas e pálpebras, troca de cabelo com e sem barba cheia. Só testado, não visto no jogo: Igualar a pele, ajuste automático, vista de comparação, predefinições da troca de cabelo.

## 15. Novidades da versão 0.69

- **Ajuste na vista de comparação:** um valor mostra o quanto a cabeça se ajusta à foto; à parte, a estrutura óssea (maçãs do rosto, testa, queixo, dorso do nariz), os terços do rosto e a simetria.
- **Procurar uma cabeça mais adequada:** primeiro o tom de pele mais próximo, depois a forma. «Usar como cabeça base» define-a como base para novos rostos.
- **Foto para rosto:** bigode e cavanhaque são reconhecidos, a pele recebe poros finos e as sobrancelhas pálidas ficam mais fortes. A cor da barba da foto só vale para doadores com textura de barba própria.
- **Estado da verificação:** visto no jogo: procura de cabeça com tom de pele adequado. Apenas testado: poros, sobrancelhas, cor da barba, novos pontos de medição.

## 16. Novidades da versão 0.69.1

- **Vista 3D mais nítida:** quando paras de rodar, a imagem é redesenhada em segundo plano em duas etapas, maior. Em Definições → Desempenho escolhe «Vista 3D»: Rápida, Equilibrada ou Qualidade máxima.
- **Placa gráfica:** com o pacote `moderngl` a placa gráfica ajuda a desenhar a imagem 3D; caso contrário usa-se automaticamente o processador. O modo «CPU» ou «Poupança de energia» desativa a placa gráfica.
- **Pré-visualização de penteados:** na janela 3D «Trocar cabelo» escolhe uma categoria (Curto, Médio, Longo, Muito volume, Rabo/carrapito, Rapado, Sem cabelo, Barba), vê as pré-visualizações e põe um penteado no teu rosto. «Adicionar pasta de penteados …» preenche as categorias.
- **Progresso e OK:** enquanto as pré-visualizações carregam e um penteado é calculado, uma barra na janela e na barra de estado da página 3D mostra o progresso. «OK» grava o penteado escolhido numa cópia e fecha a janela; o original não muda.
- **Equipa no editor de rostos:** no cartão «Base» escreve o ID e o nome da equipa e clica em «Aplicar» – vale para os rostos marcados. Em «Procurar jogador» a equipa está ao lado do ID; duplo clique na coluna «Equipa» abre «Atribuir equipa».
- **Comandos e ajuda na janela 3D:** o botão «Ajuda e comandos» está sempre visível. Escreve p. ex. «pele mais quente», «orelhas maiores», «boca mais larga», «olhos mais juntos», «igualar pele» ou «trocar cabelo». «Ajustar automaticamente» funciona com um clique, mesmo sem seleção.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Ajustar o tom de pele à foto** / **Suavizar as sobrancelhas** (ativo por predefinição): após a criação, o tom de pele é medido pela foto e ajustado, e sobrancelhas demasiado escuras são suavizadas.
- **Suavizar a pele** / **Atenuar olheiras** (desativado por predefinição): para fotos com muito contraste; suaviza manchas da pele e olheiras.
- **Barba, cabelo, luz:** o rosto só recebe a barba completa do doador se a própria foto mostrar uma; bigode e cavanhaque vêm da foto. O cabelo claro e comprido já não é escurecido. A uniformização da pele mantém a luz e as sombras da foto.
- **Escolher o melhor de 8 penteados (demora mais):** Com penteado automático a ferramenta cria 8 variantes (cerca de 4 minutos por rosto) e fica com a melhor.
- **Comparar variantes** – no editor de rosto: mostra todas as variantes com o que difere da foto. «Usar esta» volta a criar o rosto com esse penteado.

## 18. Novidades da versão 0.71

- Automático: as madeixas pintadas na testa da cabeça base são removidas. O louro claro é medido na parte clara do cabelo.
- **Verificar qualidade** (Face Editor): mostra se os ficheiros estão completos, o que difere da foto e o que pode fazer. Não confirma o aspeto no jogo.
- A janela de variantes mostra primeiro a sua foto para comparação.

## 19. Novidades da versão 0.72

- Escolha do penteado: os dadores com tranças ou madeixas pendentes são excluídos quando a sua foto não as mostra.

## 20. Novidades da versão 0.73

- Com placa gráfica a vista 3D é muito mais rápida e mantém-se nítida ao rodar. Sem ela funciona como antes.

## 21. Novidades da versão 0.74

- Após uma atualização, uma janela mostra as novidades (em inglês); volta a abrir-se pela ajuda (F1). Aí um botão copia os dados do sistema para relatar erros.

## 22. Novidades da versão 0.75

- Na página «Exportação», só o botão «Instalar no jogo» instala agora no jogo: guarda o que é substituído, permite anular e propõe acrescentar a linha em falta no sider.ini.
- Os botões repetidos foram removidos: use a barra lateral, o cabeçalho e F1.
- As atualizações são procuradas no máximo de 12 em 12 horas; uma versão nova aparece como botão em baixo à direita.
- Em janelas baixas a disposição é mais compacta, para rolar menos.

## 23. Novidades da versão 0.76

- A janela dos pacotes de rostos mostra logo a lista guardada e procura alterações muito mais depressa. «Procurar novos pacotes agora» volta a verificar quando quiser.

## 24. Novidades da versão 0.77

- As definições têm agora um «Perfil de desempenho». A escolha automática segue o seu PC; se mudar a vista 3D ou a cache, os seus valores mantêm-se. Os rostos criados são iguais em todos os perfis.

## 25. Novidades da versão 0.78

- Em ecrãs pequenos ou ampliados, as janelas e as ferramentas 3D já cabem: os botões passam para uma segunda linha e as colunas altas podem ser deslocadas.

## 26. Novidades da versão 0.79

- Após uma ação, a barra de estado mostra se terminou ou falhou, com percentagem quando há contagem. A instalação no jogo tem uma barra de progresso.

## 27. Novidades da versão 0.80

- Os diálogos e janelas de ferramentas abrem onde os deixou; os redimensionáveis mantêm também o tamanho.

## 28. Novidades da versão 0.81

- "Face com 1 clique" (página inicial e barra de fotos): escolha fotos e receba os rostos prontos. Nada é instalado no jogo.
- Fotos demasiado escuras ou com tom quente e sombras fortes num lado do rosto são compensadas antes da leitura das cores; o ficheiro da foto não é alterado.

## 29. Novidades da versão 0.82

- O espaço 3D tem o separador «Hair Studio»: escolha um penteado da biblioteca de rostos, ajuste cor, posição e tamanho, guarde como modelo e grave com «Escrever numa cópia». Sem placa gráfica a cabeça roda agora de forma muito mais fluida.

## 30. Novidades da versão 0.83

- Com a opção FLAME, um sorriso ou uma boca aberta na foto é em parte retirado da forma da cabeça.

## 31. Novidades na versão 0.84

- Os jogadores são melhor reconhecidos pelo nome do ficheiro. A coluna de estado mostra resultados incertos ou ambíguos; faça duplo clique para escolher o jogador e o programa memoriza. Com «Penteado próprio do facepack» usa-se o penteado do rosto desse jogador, se for utilizável. Pode ser mais antigo do que a sua foto.

## 32. Novidades na versão 0.85

- Modo em lote: as subpastas são equipas. Uma pré-visualização mostra o que será criado; pode definir equipas, excluir fotos e escolher jogadores. Os rostos vão para saída/equipa/ID; os existentes são ignorados. 3D: o separador «Câmara» tem controlos e a lista de teclas.
- No separador «Câmara»: rode a luz livremente (pré-visualização de material), mostre a foto no canto ou sobreponha-a semitransparente à cabeça na vista «Frente».

## 33. Novidades na versão 0.86

- A pré-visualização do lote mostra a verificação de cada foto e no fim surge um relatório (também guardado como ficheiro de texto). No separador «Câmara» pode escolher uma foto lateral para uma vista lateral e alinhá-la com quatro controlos.

## 34. Novidades na versão 0.87

- Pastas de liga: liga/equipa/foto. Na pré-visualização pode trocar uma foto e no relatório criar de novo os falhados. Em 3D, «Antes | Depois» mostra os dois estados e a foto lateral arrasta-se com o rato.

## 35. Novidades na versão 0.87.1

- Os motivos da verificação de fotos aparecem no seu idioma. A lista de luz mostra «Luz própria», a foto escolhida em «Outra foto» fica guardada com o rosto e a lista de teclas distingue rotação e inclinação.

## 36. Novidades na versão 0.88

- **Tema:** Grafite (escuro premium).
- **3D Workspace:** Vista grande (F), No rosto (G).
- **Ferramentas de foto:** Espelhar, Endireitar, Recortar (arraste uma moldura), Brilho, Contraste, Nitidez; Corrigir olhos e boca. É guardada uma cópia; o original fica igual.
- **Pausa:** Em pausa. «Retomar» cria o rosto seguinte.
- **Verificar minifaces:** Sem miniface; A mesma imagem em vários jogadores.
- **Comparar rostos:** Selecione dois a quatro rostos.
- **Recursos:** Clique direito: favorito. Arraste um mosaico para a pré-visualização ou «Face Editor» para o usar.

## 37. Novidades na versão 0.89

- **Hair Studio:** Novas categorias de penteado: Crew Cut, French Crop, Textured Crop, Risca ao meio, Risca ao lado, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Encaracolado, Ondulado.
- Para atribuir: clica num penteado e escolhe em «Categoria própria». As novas categorias ficam vazias até atribuíres; uma por penteado. Também valem no explorador de recursos e ao trocar o cabelo.
- Curto, médio e comprido são agora definidos pelo comprimento do cabelo; a barba não conta. Volta a ler a biblioteca uma vez no explorador de recursos.
- «Muito curto» volta a encontrar penteados, também ao criar a partir de fotos.
- **Biblioteca de penteados:** Categorias à esquerda, penteados numa cabeça neutra, vista de frente ou de trás, três tamanhos. Um clique mostra o penteado na tua cara; só se escreve numa cópia.
- Troca de cabelo: algumas cabeças de cabelo comprido já não ficam com uma mancha na nuca após um corte curto.
- Muitos penteados já estão pré-ordenados por estilo (sugestão avaliada por imagens). A sua escolha prevalece sempre.
- As categorias vazias já não são mostradas.
- A verificação de pacotes em segundo plano já não volta à página 1 quando nada mudou.
- A leitura da biblioteca aparece agora também no fundo da janela principal.
- Numa categoria de estilo, um «?» sob a imagem indica que é apenas uma sugestão.
- Editor de cabelo no Hair Studio: filtra os penteados existentes por comprimento, textura, volume, risca e lados.

## 38. Novidades na versão 0.90

- **⚡ Face com 1 clique …** ◀
- **Face Editor:** Adicionar fotos ▾ · Editar foto ▾
- **Janela principal:** Automático (ecrã) ⛶
- **Foto ao lado** → 3D Workspace
- **Rugas / idade**, também como relevo (verificar no jogo) → Igualar a pele
- **Conta-gotas: tom de uma imagem …** → Igualar a pele
- **Espelhar penteado** → Biblioteca de penteados
- **Apagar pré-visualizações** → Desempenho e hardware
- **Importar pacote de rostos de ZIP …**
- **Colar imagem da área de transferência (Ctrl+V)**
- **Editar no Blender:** O Blender abre com rosto e cabelo. Modele e guarde com Ctrl+S. Não adicione nem apague vértices.
- **Editar no Blender:** Não aplicado – o rosto fica como está: Falta um objeto ou foi renomeado; As faces ou a ordem dos vértices foram alteradas. O rosto mudou entretanto. Abra-o de novo no Blender.
- **+1:** Mesmo penteado também em
- **Não utilizável como penteado:** Este filtro em Assets mostra esses rostos; clique num para ver o motivo.
- Algumas cabeças são construídas de forma diferente das outras. Se o couro cabeludo não servir, o penteado não é oferecido; o filtro indica o motivo.
- **Ligar uma biblioteca de penteados:** Os ficheiros ficam onde estão; nada é copiado.
- **Remover a fita do cabelo:** Quando o programa escolhe o penteado, espelha-o de acordo com a foto e omite a fita do cabelo.
- **Só bigode:** Ao usar a barba também pode usar apenas o bigode ou apenas a barba do queixo e das faces (só em barbas com peças 3D próprias).
- **Predefinições (incluído):** Os modelos incluídos contêm apenas números, nenhum penteado. Se faltar o original, é escolhido o mais parecido das suas pastas, ou nenhum se nada servir. A primeira pesquisa pode demorar alguns minutos.
- As partes dos olhos no modelo de cabelo são omitidas na troca. O rosto mantém os seus próprios olhos.
- **Antes e depois lado a lado:** Na biblioteca de penteados, as setas percorrem os penteados.
- **Gravação sem perdas:** ao guardar uma textura só são recalculados os blocos 4×4 alterados; o resto fica inalterado.
- Antes de guardar uma textura, o programa mostra o formato, a resolução, o tamanho do ficheiro e a parte da área alterada.
- No Estúdio de texturas, as linhas UV mostram onde os modelos ficam na textura e quantos triângulos ficam de fora.
- O Estúdio de camadas memoriza as camadas por face e textura e mostra-as novamente da próxima vez; o facepack fica inalterado.
- **Apresentação nítida:** Aplica-se a partir do próximo arranque. Com escala do Windows a 125 ou 150 % o texto fica nítido; as imagens parecem proporcionalmente menores.
- Quando há várias tarefas em simultâneo, o rodapé mostra cada uma; a criação de faces pode ser parada.
- **Desligar no fim:** caixa junto ao botão de parar. Após a criação o PC desliga depois de uma contagem de 60 segundos; «Não desligar» cancela. Se parar, fica ligado. A caixa está desativada em cada arranque.
- Modo lote → **Equipa completa**
- **Várias pastas:** Depois da primeira pasta, «Equipa completa» pergunta se deve juntar outra. Com várias pastas, uma pasta sem subpastas é uma equipa própria com o nome da pasta.
- **Várias caras ao mesmo tempo:** Ao criar várias caras, são feitas até 4 em simultâneo, se a memória e o processador o permitirem. Não com «a melhor de 8», poupança de energia nem em projetos.
- **Pasta do clube:** Uma cara com equipa (introduzir ID/nome da equipa, «Usar») é criada em `saída\<nome>`; caso contrário, diretamente na saída. As já criadas não são movidas.
- **Imagens da equipa:** Após «Equipa completa», a pasta da equipa tem `Screenshots` com uma imagem por jogador e `squad_overview.png` com todos (requer renderizar o resultado).
- **Escolha do penteado:** Protetores de cabeça e fitas já não são escolhidos automaticamente; rastas e tranças só quando nada mais serve ou a própria cabeça do jogador as tem. Na janela de penteados pode escolher qualquer um.
- **Olhos:** Ao ajustar a cabeça à foto, os dois olhos ficam à mesma distância do centro, à mesma altura e profundidade, para o jogador não parecer estrábico no jogo. Volte a criar os rostos anteriores.
- **Relatório de qualidade:** Em «Exportar», o «Relatório de qualidade» verifica os rostos selecionados (ou todos): ficheiros, texturas, minifaces, diferenças para a foto, equipas e destino. Só muda o que clicar.
- **O que deve ficar na pasta da equipa?** Ao iniciar «Equipa completa» escolhe o que fica na pasta além das pastas dos jogadores e de «Screenshots». Só se apaga após uma criação totalmente bem-sucedida.
- O «Relatório de qualidade» também verifica malhas e olhos, assinala olhos e cabelo em 3D e corrige os olhos com cópia. Antes de exportar os erros voltam a ser mostrados.
- Barba de outro doador (ID, vazio = nenhuma) („Escolher a barba por imagem“) Bigode · Pera · Barba cheia: „Procurar em tudo“. „De acordo com a foto“. Barba inteira / Só bigode / Só queixo e faces.
- Correspondência com a foto: 0–100 de 100.
- Melhorar automaticamente (vários min).
- **Visão do plantel:** Clique num rosto para abrir o editor. Primeiro os que precisam de trabalho.
- **Procurar lacunas:** Lista CSV com nome ou ID, equipa e, se quiser, avaliação. Sem ID, o nome é procurado no Player.bin. Duplo clique abre a pesquisa de imagens.
- **Criar pack de rostos:** O ZIP contém os ficheiros do jogo, minirrostos, uma imagem, a lista de jogadores e instruções em alemão e inglês. Sem fotos.
- **Adotar equipas**
- **Mais fotos:** Duas a quatro fotos de frente melhoram a forma da cabeça. Todas devem mostrar o mesmo jogador.
