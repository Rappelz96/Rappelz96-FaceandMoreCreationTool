# Rappelz96 FaceandMore CreationTool – Tutorial per principianti

> Traduzione dell'assistente, non verificata da madrelingua. Versione di riferimento: [TUTORIAL_en.md](TUTORIAL_en.md). Stato descritto: **0.69.0 (beta)**.

Il programma crea volti per PES 2021 / Football Life (Windows) a partire da foto.

> **Importante**: servono le **tue cartelle di volti PES** (volti e acconciature). File di gioco, `Player.bin` e foto non sono inclusi. Il programma **non tocca mai la cartella del gioco**: i volti finiti li copi tu. Fai prima un backup.

## 1. Installazione
1. Scarica il pacchetto Windows completo da **Releases** su GitHub ed estrai **l'intera cartella** in un percorso scrivibile (non in «Programmi»).
2. Avvia `Rappelz96-FaceandMoreCreationTool.exe` o `Start_FaceForge.bat`. Python non serve.
3. Per una nuova beta usa una **cartella nuova**.

## 2. Primo avvio
Apri **Impostazioni**; la procedura guidata imposta tutto: cartelle dei volti, **cartella di output**, `Player.bin` (facoltativo), pacchetti di volti (più ce ne sono, migliori i suggerimenti), prestazioni (CPU/GPU), lingua e tema (anche **Cyber Blue**). La **home** mostra volti e progetti recenti, ultime esportazioni e una diagnosi.

## 3. Creare un volto da una foto
1. Pagina **Foto**: trascina le foto nell'elenco.
2. Inserisci l'**ID giocatore** (nome della cartella) e il nome.
3. Foto buona: frontale, luce uniforme, volto grande, bocca chiusa. Aiutano anche foto di profilo.
4. **Guide** sulla foto: ovale, linea degli occhi, asse centrale, terzi; viene mostrata l'inclinazione.
5. Avvia **Crea** o **Crea tutto**; si vedono avanzamento e tempo residuo. Dopo il primo volto completato il tempo rimanente diventa più preciso; il programma ricorda la durata per volto.
6. Alla fine l'elenco degli **avvisi** (bocca aperta, acconciatura incerta…) mostra cosa non corrisponde ancora alla foto.
I volti sono nella cartella di output (una cartella per ID). **Carica cartella di output …** li riporta nell'elenco.

## 4. Ritocco (editor)
Clic destro su un volto → ritocco. Cursori di **colore** e **forma**; **prima/dopo**; i valori sono **sempre assoluti rispetto all'originale** (nulla si somma; tutto a zero = originale). **Profili** riutilizzabili; **Applica profilo alla selezione …** (clic destro, più volti) con avanzamento, rapporto e **Annulla**. Pennello di ritocco, correzione automatica delle macchie, uniformità del tono della pelle. Controlla gli **occhi** dopo modifiche di forma.

## 5. Finestra 3D
Tasto sinistro: ruota; destro: sposta; rotella: zoom. Viste (fronte/sinistra/destra/alto) in alto a destra, barra degli strumenti in basso. La casella di confronto mostra lo stato salvato. Parti separate (cuoio capelluto, capelli, barba). **Regola capelli / barba**: piccole correzioni limitate (±5 mm, 95–105 %, ±5°). Pennello di scultura: **Salva copia**; l'originale non viene sovrascritto.

## 6. Gli occhi
**Altezza (X)**: positivo = **su**; **profondità (Y)**: positivo = **indietro** – *confermati nel gioco*. **Distanza (Z)**: opposta per ciascun occhio – *dedotta da immagini*. Un passo di 0,005 è già ben visibile; collega, specchio, media, annulla/ripeti (Ctrl+Z / Ctrl+Y), diagnosi e finestra **vista 3D** con cinque viste. Prima di salvare viene creato un backup di `face.fpk`.

## 7. Studio texture
Elenco delle texture, striscia di miniature, canali RGBA/RGB/R/G/B/A grezzi (senza interpretazione), cursore prima/dopo, **esporta PNG** e **importa PNG in una copia** (solo stessa dimensione; l'originale resta intatto). *Confermato nel gioco: una texture importata compare.* La riscrittura aggiunge un lieve rumore di compressione.

## 8. Studio miniface
Il miniface è la piccola immagine del giocatore (formazione, scheda). Scegli una foto, regola zoom e spostamento e salva `player_<ID>.dds` (256×256, DXT5); il precedente diventa `.backup`. *Formato, percorso e trasparenza confermati nel gioco.* In una mod: `common\render\symbol\player\<ID>.dds`.

## 9. Asset, progetti, squadre
**Asset**: sfoglia volti e acconciature (ricerca, categorie, filtro colore, preferiti). **Progetti**: salvataggio con versioni, archivi. **Assegna squadra …**: ID e nome li inserisci tu; all'esportazione può nascere una cartella per squadra.

## 10. Esportazione
Cartella o ZIP, con un layout (da A a D). Prima di ogni esportazione il **controllo** verifica volti danneggiati, texture mancanti, ID doppi o non validi e destinazioni esistenti: gli **errori** bloccano, gli **avvisi** chiedono conferma; una destinazione sostituita resta come cartella `.backup`. Poi **tu** copi la cartella nella mod del gioco, ad es. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, ed esci e riapri la schermata del giocatore.

## 11. Aggiornamenti
**Impostazioni → Aggiornamenti**: cerca, installa dal web o da ZIP; backup prima dell'installazione, ripristino possibile. È una beta: salva i volti importanti.

## 12. Se qualcosa non va
Volto ≠ foto: leggi gli avvisi, foto migliore, correggi nell'editor. Macchie: correzione automatica/pennello. Acconciatura: altra scelta in Asset. Occhi: passi piccoli + vista 3D. Esportazione bloccata: risolvi l'elenco del controllo. Nel gioco non cambia nulla: cartella mod giusta? ID giusto? Riapri la schermata del giocatore.

## 13. Cosa è verificato nel gioco (0.69.0, un volto)
**Confermato**: assi degli occhi X e Y, importazione texture, file miniface. **Testato, non verificato nel gioco**: il resto. **Non ancora**: specchio dei capelli.

## 14. Novità della versione 0.68

- **Cambio capelli:** Porta i capelli (e, se vuoi, la barba) di un altro volto sul tuo. Il colore dei capelli si può scegliere, anche liberamente con il selettore colore. «Prima / dopo» cambia la vista e le buone impostazioni si salvano come preset. Con «Prendi la barba del donatore» disattivato non resta nemmeno una barba piena.
- **Uniforma la pelle:** Nello spazio di lavoro 3D il pulsante «Uniforma la pelle …» uniforma tono, lucentezza e colore su sopracciglia e palpebre, mostra l’anteprima sulla testa 3D e scrive il risultato in una copia.
- **Adattamento automatico capelli / barba:** Il pulsante «Adatta automaticamente (1 clic)» imposta i cursori al posto tuo. Annulla con Ctrl+Z.
- **Vista di confronto:** Foto e volto si possono sovrapporre o affiancare. Mostra anche, come prima / dopo, cosa ha cambiato una modifica sul volto.
- **Pelle da foto:** Lucentezza e toni arancioni su sopracciglia e palpebre vengono attenuati alla creazione e il colore viene accordato al resto della pelle.
- **Stato delle verifiche:** Confermato nel gioco: lucentezza e colore della pelle su sopracciglia e palpebre, cambio capelli con e senza barba piena. Solo testato, non visto nel gioco: Uniforma la pelle, adattamento automatico, vista di confronto, preset del cambio capelli.

## 15. Novità della versione 0.69

- **Adattamento nella vista di confronto:** un valore mostra quanto la testa si adatta alla foto; a parte struttura ossea (zigomi, fronte, mento, dorso del naso), terzi del viso e simmetria.
- **Cercare una testa più adatta:** prima il tono di pelle più vicino, poi la forma. «Usa come testa base» la imposta come base per nuovi volti.
- **Foto in volto:** baffi e pizzetto vengono riconosciuti, la pelle riceve pori sottili, le sopracciglia chiare diventano più forti. Il colore della barba dalla foto vale solo per donatori con una texture di barba propria.
- **Stato delle verifiche:** visto nel gioco: ricerca della testa con tono di pelle adatto. Solo testato: pori, sopracciglia, colore della barba, nuovi punti di misura.

## 16. Novità della versione 0.69.1

- **Vista 3D più nitida:** quando smetti di ruotare, l’immagine viene ridisegnata in secondo piano in due fasi, più grande. In Impostazioni → Prestazioni scegli «Vista 3D»: Veloce, Bilanciata o Massima qualità.
- **Scheda grafica:** con il pacchetto `moderngl` la scheda grafica aiuta a disegnare l’immagine 3D; altrimenti si usa automaticamente la CPU. La modalità «CPU» o «Risparmio energetico» disattiva la scheda grafica.
- **Anteprima acconciature:** nella finestra 3D «Cambia capelli» scegli una categoria (Corti, Medi, Lunghi, Molto volume, Coda/chignon, Rasati, Senza capelli, Barba), guarda le anteprime e metti un’acconciatura sul tuo viso. «Aggiungi cartella di acconciature …» riempie le categorie.
- **Avanzamento e OK:** mentre si caricano le anteprime e si calcola un’acconciatura, una barra nella finestra e nella barra di stato della pagina 3D mostra l’avanzamento. «OK» scrive l’acconciatura scelta in una copia e chiude la finestra; l’originale resta invariato.
- **Squadra nell’editor dei volti:** nella scheda «Base» scrivi ID e nome della squadra e fai clic su «Applica» – vale per i volti selezionati. In «Cerca giocatore» la squadra è accanto all’ID; doppio clic sulla colonna «Squadra» apre «Assegna squadra».
- **Comandi e aiuto nella finestra 3D:** il pulsante «Aiuto e comandi» è sempre visibile. Scrivi ad es. «pelle più calda», «orecchie più grandi», «bocca più larga», «occhi più vicini», «abbina pelle» o «cambia capelli». «Adatta automaticamente» funziona con un clic, anche senza selezione.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Adatta il tono della pelle alla foto** / **Attenua le sopracciglia** (attivo per impostazione): dopo la creazione il tono della pelle viene misurato sulla foto e corretto, le sopracciglia troppo scure vengono attenuate.
- **Leviga la pelle** / **Attenua le occhiaie** (disattivato per impostazione): per foto molto contrastate; leviga le macchie della pelle e le occhiaie scure.
- **Barba, capelli, luce:** il volto riceve la barba piena del donatore solo se la foto ne mostra una; baffi e pizzetto vengono dalla foto. I capelli lunghi e chiari non vengono più scuriti. L’uniformazione della pelle conserva luci e ombre della foto.
- **Scegli la migliore di 8 acconciature (più lento):** Con l’acconciatura automatica lo strumento crea 8 varianti (circa 4 minuti a volto) e tiene la migliore.
- **Confronta le varianti** – nell’editor del volto: mostra tutte le varianti con ciò che differisce dalla foto. «Usa questa» ricrea il volto con quell’acconciatura.

## 18. Novità della versione 0.71

- Automatico: le ciocche dipinte sulla fronte della testa base vengono rimosse. Il biondo chiaro è misurato sulla parte chiara dei capelli.
- **Controlla qualità** (Face Editor): mostra se i file sono completi, cosa differisce dalla foto e cosa puoi fare. Non conferma l'aspetto nel gioco.
- La finestra delle varianti mostra per prima la tua foto per il confronto.

## 19. Novità della versione 0.72

- Scelta dell’acconciatura: i donatori con trecce o ciocche pendenti vengono esclusi se la tua foto non ne mostra.

## 20. Novità della versione 0.73

- Con una scheda grafica la vista 3D è molto più veloce e resta nitida durante la rotazione. Senza, funziona come prima.

## 21. Novità della versione 0.74

- Dopo un aggiornamento una finestra mostra le novità (in inglese); si riapre dalla guida (F1). Lì un pulsante copia le informazioni di sistema per le segnalazioni.

## 22. Novità della versione 0.75

- Nella pagina «Esportazione» ora solo il pulsante «Installa nel gioco» installa nel gioco: salva ciò che sostituisce, permette di annullare e propone di aggiungere la riga mancante in sider.ini.
- I pulsanti doppi sono stati rimossi: usa la barra laterale, l’intestazione e F1.
- Gli aggiornamenti vengono cercati al massimo ogni 12 ore; una nuova versione appare come pulsante in basso a destra.
- Nelle finestre basse il layout è più compatto, così si scorre meno.

## 23. Novità della versione 0.76

- La finestra dei pacchetti di volti mostra subito l’elenco salvato e cerca le modifiche molto più velocemente. «Cerca nuovi pacchetti ora» ricontrolla su richiesta.

## 24. Novità della versione 0.77

- Nelle impostazioni c’è ora un «Profilo prestazioni». La scelta automatica segue il tuo PC; se cambi tu la vista 3D o la cache, i tuoi valori restano. I volti creati sono uguali con ogni profilo.

## 25. Novità della versione 0.78

- Su schermi piccoli o ingranditi finestre e strumenti 3D ora ci stanno: i pulsanti passano su una seconda riga e le colonne alte si possono scorrere.

## 26. Novità della versione 0.79

- Dopo un’azione la barra di stato mostra se è riuscita o fallita, con la percentuale dove si può contare. L’installazione nel gioco ha una barra di avanzamento.

## 27. Novità della versione 0.80

- Finestre di dialogo e strumenti si aprono dove li hai lasciati; quelli ridimensionabili mantengono anche la dimensione.

## 28. Novità della versione 0.81

- «Face con 1 clic» (pagina iniziale e barra delle foto): scegli le foto e ottieni i volti finiti. Nel gioco non viene installato nulla.
- Le foto troppo scure o con dominante calda e le ombre nette su un lato del viso vengono compensate prima di leggere i colori; il file della foto non viene modificato.

## 29. Novità della versione 0.82

- Lo spazio 3D ha la scheda «Hair Studio»: scegli un’acconciatura dalla libreria dei volti, regola colore, posizione e dimensione, salvala come modello e scrivila con «Scrivi in una copia». Senza scheda grafica la testa ora ruota molto più fluidamente.

## 30. Novità della versione 0.83

- Con l’opzione FLAME, un sorriso o una bocca aperta nella foto vengono in parte tolti dalla forma della testa.

## 31. Novità della versione 0.84

- I giocatori vengono riconosciuti meglio dal nome del file. La colonna di stato segnala risultati incerti o ambigui; con un doppio clic scegli il giocatore e il programma lo ricorda. Con «Acconciatura del giocatore dal facepack» si usa l'acconciatura del suo volto, se utilizzabile. Può essere più vecchia della tua foto.

## 32. Novità della versione 0.85

- Modalità batch: le sottocartelle sono squadre. Un'anteprima mostra cosa verrà creato; puoi assegnare squadre, escludere foto e scegliere giocatori. I volti vanno in output/squadra/ID; quelli esistenti vengono saltati. 3D: la scheda «Telecamera» ha cursori e l'elenco dei tasti.
- Nella scheda «Telecamera»: ruota liberamente la luce (anteprima materiale), mostra la foto nell'angolo o sovrapponila semitrasparente alla testa nella vista «Fronte».

## 33. Novità della versione 0.86

- L'anteprima del batch mostra il controllo di ogni foto e al termine compare un rapporto (salvato anche come file di testo). Nella scheda «Telecamera» puoi scegliere una foto laterale per una vista laterale e allinearla con quattro cursori.

## 34. Novità della versione 0.87

- Cartelle per campionato: campionato/squadra/foto. Nell'anteprima puoi sostituire una foto e dal rapporto ricreare i falliti. In 3D «Prima | Dopo» mostra entrambi gli stati e la foto laterale si trascina con il mouse.

## 35. Novità della versione 0.87.1

- I motivi del controllo foto compaiono nella tua lingua. L'elenco luci mostra «Luce personale», la foto scelta con «Altra foto» viene ricordata con il volto e l'elenco tasti distingue rotazione e inclinazione.

## 36. Novità della versione 0.88

- **Tema:** Grafite (scuro premium).
- **3D Workspace:** Vista grande (F), Sul volto (G).
- **Strumenti foto:** Specchia, Raddrizza, Ritaglia (trascina un riquadro), Luminosità, Contrasto, Nitidezza; Correggi occhi e bocca. Viene salvata una copia; l’originale resta invariato.
- **Pausa:** In pausa. «Riprendi» crea il volto successivo.
- **Controlla miniface:** Senza miniface; Stessa immagine per più giocatori.
- **Confronta volti:** Seleziona da due a quattro volti.
- **Risorse:** Clic destro: preferito. Trascina un riquadro sull’anteprima o su «Face Editor» per usarlo.

## 37. Novità della versione 0.89

- **Hair Studio:** Nuove categorie di acconciature: Crew Cut, French Crop, Textured Crop, Riga in mezzo, Riga di lato, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Ricci, Mossi.
- Per assegnare: fai clic su un’acconciatura e scegli in «Categoria personale». Le nuove categorie restano vuote finché non assegni; una per acconciatura. Valgono anche nel browser delle risorse e nel cambio capelli.
- Corti, medi e lunghi ora dipendono dalla lunghezza dei capelli; la barba non conta. Rileggi una volta la libreria nel browser delle risorse.
- «Molto corta» trova di nuovo acconciature, anche quando si crea dalle foto.
- **Libreria di acconciature:** Categorie a sinistra, acconciature su una testa neutra, vista davanti o da dietro, tre dimensioni. Un clic mostra l’acconciatura sul tuo viso; si scrive solo in una copia.
- Cambio capelli: alcune teste con capelli lunghi non conservano più una chiazza sulla nuca dopo un taglio corto.
- Molte acconciature sono ora preordinate per stile (suggerimento stimato dalle immagini). La tua scelta ha sempre la precedenza.
- Le categorie vuote non vengono più mostrate.
- Il controllo dei pacchetti in background non torna più a pagina 1 se non è cambiato nulla.
- La lettura della libreria ora compare anche in basso nella finestra principale.
- In una categoria di stile, un «?» sotto l’immagine indica che è solo un suggerimento.
- Editor capelli in Hair Studio: filtra le acconciature esistenti per lunghezza, texture, volume, riga e lati.

## 38. Novità della versione 0.90

- **⚡ Face con 1 clic …** ◀
- **Face Editor:** Aggiungi foto ▾ · Modifica foto ▾
- **Finestra principale:** Automatica (schermo) ⛶
- **Foto accanto** → 3D Workspace
- **Rughe / età**, anche come rilievo (controllare in gioco) → Uniforma la pelle
- **Contagocce: tono da immagine …** → Uniforma la pelle
- **Specchia acconciatura** → Libreria di acconciature
- **Elimina anteprime** → Prestazioni e hardware
- **Importa pacchetto volti da ZIP …**
- **Incolla immagine dagli appunti (Ctrl+V)**
- **Modifica in Blender:** Blender si apre con viso e capelli. Modella e salva con Ctrl+S. Non aggiungere né eliminare vertici.
- **Modifica in Blender:** Non riportato – il viso resta invariato: Un oggetto manca o è stato rinominato; Sono cambiate le facce o l’ordine dei vertici. Il viso è cambiato nel frattempo. Riaprilo in Blender.
- **+1:** Stessa pettinatura anche in
- **Non utilizzabile come pettinatura:** Questo filtro in Assets mostra questi visi; fai clic su uno per leggere il motivo.
- Alcune teste sono costruite diversamente dalle altre. Se il cuoio capelluto non è compatibile, l’acconciatura non viene proposta; il filtro ne indica il motivo.
- **Collega una libreria di acconciature:** I file restano dove sono; non viene copiato nulla.
- **Rimuovi la fascia:** Quando è il programma a scegliere l’acconciatura, la specchia in base alla foto e tralascia la fascia.
- **Solo baffi:** Quando si prende la barba si possono prendere anche solo i baffi o solo la barba di mento e guance (solo per barbe con parti 3D proprie).
- **Preimpostazioni (incluso):** I modelli inclusi contengono solo numeri, nessuna acconciatura. Se manca l’originale, viene scelta la più simile dalle tue cartelle, o nessuna se nulla è adatto. La prima ricerca può richiedere alcuni minuti.
- Le parti degli occhi nel modello dei capelli vengono omesse nello scambio. Il viso conserva i propri occhi.
- **Prima e dopo affiancati:** Nella libreria delle pettinature le frecce scorrono le pettinature.
- **Salvataggio senza perdite:** Salvando una texture vengono ricalcolati solo i blocchi 4×4 modificati; il resto resta invariato.
- Prima di salvare una texture, il programma mostra formato, risoluzione, dimensione del file e quota di area modificata.
- Nello Studio texture le linee UV mostrano dove si trovano i modelli sulla texture e quanti triangoli restano fuori.
- Lo Studio livelli ricorda i livelli per volto e texture e li mostra di nuovo la volta successiva; il facepack resta invariato.
- **Visualizzazione nitida:** Vale dal prossimo avvio. Con il ridimensionamento di Windows al 125 o 150 % il testo diventa nitido; le immagini sembrano in proporzione più piccole.
- Se più attività sono in corso, il piè di pagina le elenca una per una; la creazione dei volti si può fermare.
- **Spegni al termine:** casella accanto al pulsante di arresto. Dopo la creazione il PC si spegne dopo un conto alla rovescia di 60 secondi; «Non spegnere» annulla. Se interrompi, resta acceso. La casella è disattivata a ogni avvio.
- Modalità batch → **Squadra completa**
- **Più cartelle:** Dopo la prima cartella, «Squadra completa» chiede se aggiungerne un’altra. Con più cartelle, una cartella senza sottocartelle è una squadra a sé, con il nome della cartella.
- **Più volti insieme:** Quando si creano più volti, ne vengono creati fino a 4 contemporaneamente se memoria e processore lo permettono. Non con «la migliore di 8», risparmio energetico o nei progetti.
- **Cartella del club:** Un volto con squadra (inserire ID/nome squadra, «Usa») viene creato in `output\<nome>`, altrimenti direttamente nell’output. Quelli già creati non vengono spostati.
- **Immagini della squadra:** Dopo «Squadra completa», la cartella della squadra contiene `Screenshots` con un’immagine per giocatore e `squad_overview.png` con tutti (richiede il rendering del risultato).
- **Scelta dell’acconciatura:** Caschetti protettivi e fasce non vengono più scelti automaticamente; dreadlock e treccine solo se non va bene altro o se li ha la testa del giocatore stesso. Nella finestra delle acconciature puoi scegliere qualsiasi.
- **Occhi:** Adattando la testa alla foto, i due occhi restano alla stessa distanza dal centro, alla stessa altezza e profondità, così il giocatore non appare strabico nel gioco. Ricrea i volti fatti prima.
- **Rapporto qualità:** In «Esporta», «Rapporto qualità» controlla i volti selezionati (altrimenti tutti): file, texture, miniface, differenze dalla foto, squadre e destinazione. Cambia solo ciò che clicchi tu.
- **Cosa deve restare nella cartella della squadra?** Avviando «Squadra intera» scegli cosa resta nella cartella oltre alle cartelle dei giocatori e a «Screenshots». Si elimina solo dopo una creazione completamente riuscita.
- Il «Rapporto qualità» controlla anche mesh e occhi, cerchia occhi e capelli in 3D e corregge gli occhi con copia. Prima dell’esportazione gli errori vengono mostrati di nuovo.
- Barba di un altro donatore (ID, vuoto = nessuna) („Scegli la barba da immagine“) Baffi · Pizzetto · Barba piena: „Cerca in tutto“. „Adatta alla foto“. Barba intera / Solo baffi / Solo mento e guance.
- Corrispondenza con la foto: 0–100 su 100.
- Migliora automaticamente (alcuni min).
- **Panoramica rosa:** Clic su un volto per aprire l’editor. Prima quelli da migliorare.
- **Trova mancanti:** Elenco CSV con nome o ID, squadra e, se vuoi, valutazione. Senza ID il nome viene cercato in Player.bin. Il doppio clic apre la ricerca immagini.
- **Crea pacchetto volti:** Lo ZIP contiene i file di gioco, i minivolti, un’immagine, l’elenco dei giocatori e istruzioni in tedesco e inglese. Senza foto.
- **Adotta squadre**
- **Altre foto:** Da due a quattro foto frontali migliorano la forma della testa. Tutte devono mostrare lo stesso giocatore.
