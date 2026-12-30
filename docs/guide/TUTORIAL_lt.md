# Rappelz96 FaceandMore CreationTool – Vadovas pradedantiesiems

> Vertimą atliko asistentas, gimtakalbiai jo netikrino. Pavyzdys: [TUTORIAL_en.md](TUTORIAL_en.md). Aprašyta versija: **0.69.0 (beta)**.

Programa iš nuotraukų kuria veidus PES 2021 / Football Life (Windows).

> **Svarbu**: reikia **savo PES veidų aplankų** (veidai ir šukuosenos). Žaidimo failų, `Player.bin` ir nuotraukų nėra. Programa **niekada neliečia žaidimo aplanko**: paruoštus veidus nukopijuojate patys. Pirmiausia pasidarykite atsarginę kopiją.

## 1. Diegimas
1. Atsisiųskite pilną „Windows“ paketą skiltyje **Releases** GitHub'e ir išpakuokite **visą aplanką** į vietą, kur galite rašyti (ne į «Program Files»).
2. Paleiskite `Rappelz96-FaceandMoreCreationTool.exe` arba `Start_FaceForge.bat`. „Python“ diegti nereikia.
3. Kiekvienai naujai beta versijai naudokite **naują aplanką**.

## 2. Pirmas paleidimas
Atidarykite **Nustatymai**; vedlys veda žingsnis po žingsnio: veidų aplankai, **išvesties aplankas**, `Player.bin` (neprivaloma), veidų paketai (kuo daugiau, tuo geresni pasiūlymai), našumas (CPU/GPU), kalba ir tema (taip pat **Cyber Blue**). **Pradžios puslapyje** rodomi paskutiniai veidai ir projektai, paskutiniai eksportai ir diagnostika.

## 3. Veido kūrimas iš nuotraukos
1. Puslapis **Nuotraukos**: nuvilkite nuotraukas į sąrašą.
2. Įveskite **žaidėjo ID** (aplanko pavadinimas) ir vardą.
3. Gera nuotrauka: iš priekio, tolygus apšvietimas, didelis veidas, uždara burna. Padeda ir profilio nuotraukos.
4. **Pagalbinės linijos** ant nuotraukos: ovalas, akių linija, centrinė ašis, trečdaliai; rodomas pasvirimas.
5. Paleiskite **Sukurti** arba **Sukurti viską**; matoma eiga ir likęs laikas. Po pirmo baigto veido likęs laikas tampa tikslesnis; programa įsimena vieno veido trukmę.
6. Pabaigoje **pastabų** sąrašas (atvira burna, neaiški šukuosena …) parodo, kas dar neatitinka nuotraukos.
Veidai yra išvesties aplanke (vienas aplankas kiekvienam ID). **Nuskaityti išvesties aplanką …** grąžina juos į sąrašą.

## 4. Apdorojimas (redaktorius)
Spustelėkite veidą dešiniuoju klavišu → apdorojimas. **Spalvos** ir **formos** šliaužikliai; **prieš/po**; reikšmės **visada absoliučios originalo atžvilgiu** (niekas nesisumuoja; viskas ties nuliu = originalas). Pakartotinai naudojami **profiliai**; **Taikyti profilį pasirinkimui …** (dešinysis klavišas, keli veidai) su eiga, ataskaita ir **Atšaukti**. Retušavimo teptukas, automatinis dėmių taisymas, odos tono suvienodinimas. Pakeitę formą patikrinkite **akis**.

## 5. 3D langas
Kairysis klavišas: sukti; dešinysis: perkelti; ratukas: keisti mastelį. Vaizdai (iš priekio/kairė/dešinė/iš viršaus) viršuje dešinėje, įrankių juosta apačioje. Palyginimo langelis rodo išsaugotą būseną. Dalys atskirai (galvos oda, plaukai, barzda). **Derinti plaukus / barzdą**: nedidelės ribotos pataisos (±5 mm, 95–105 %, ±5°). Skulptavimo teptukas: **Įrašyti kopiją**; originalas neperrašomas.

## 6. Akys
**Aukštis (X)**: teigiama = **aukštyn**; **gylis (Y)**: teigiama = **atgal** – *patvirtinta žaidime*. **Atstumas (Z)**: priešingai kiekvienai akiai – *išvesta iš vaizdų*. 0,005 žingsnis jau aiškiai matomas; susieti, atspindėti, vidurkis, atšaukti/kartoti (Ctrl+Z / Ctrl+Y), diagnostika ir **3D vaizdo** langas su penkiais vaizdais. Prieš įrašant padaroma `face.fpk` atsarginė kopija.

## 7. Tekstūrų studija
Tekstūrų sąrašas, miniatiūrų juosta, kanalai RGBA/RGB/R/G/B/A neapdoroti (be interpretacijos), prieš/po šliaužiklis, **eksportuoti PNG** ir **importuoti PNG į kopiją** (tik to paties dydžio; originalas lieka nepaliestas). *Patvirtinta žaidime: importuota tekstūra atsiranda.* Perrašymas prideda nedidelį glaudinimo triukšmą.

## 8. „Miniface“ studija
„Miniface“ – mažas žaidėjo paveikslėlis (sudėtis, žaidėjo kortelė). Pasirinkite nuotrauką, nustatykite mastelį ir poslinkį ir įrašykite `player_<ID>.dds` (256×256, DXT5); senasis tampa `.backup`. *Formatas, kelias ir permatomumas patvirtinti žaidime.* Mode: `common\render\symbol\player\<ID>.dds`.

## 9. Ištekliai, projektai, komandos
**Ištekliai**: veidų ir šukuosenų naršymas (paieška, kategorijos, spalvų filtras, mėgstamiausi). **Projektai**: įrašymas su versijomis, archyvai. **Priskirti komandą …**: ID ir pavadinimą įvedate patys; eksportuojant gali atsirasti aplankas kiekvienai komandai.

## 10. Eksportas
Aplankas arba ZIP, su išdėstymu (A–D). Prieš kiekvieną eksportą **patikra** ieško sugadintų veidų, trūkstamų tekstūrų, pasikartojančių ar netinkamų ID ir esamų tikslų: **klaidos** sustabdo, **pastabos** paklausia; pakeistas tikslas lieka kaip `.backup` aplankas. Tada **jūs** nukopijuojate aplanką į žaidimo modą, pvz., `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, ir iš naujo atidarote žaidėjo ekraną.

## 11. Atnaujinimai
**Nustatymai → Atnaujinimai**: ieškoti, įdiegti iš interneto arba ZIP; atsarginė kopija prieš diegimą, galima atkurti. Tai beta versija: svarbius veidus saugokite atskirai.

## 12. Jei kas nors neveikia
Veidas ≠ nuotrauka: perskaitykite pastabas, geresnė nuotrauka, taisykite redaktoriuje. Dėmės: automatinis taisymas/teptukas. Šukuosena: kitas pasirinkimas Ištekliuose. Akys: maži žingsniai + 3D vaizdas. Eksportas sustojo: išspręskite patikros sąrašą. Žaidime niekas nesikeičia: tinkamas modo aplankas? tinkamas ID? Iš naujo atidarykite žaidėjo ekraną.

## 13. Kas patikrinta žaidime (0.69.0, vienas veidas)
**Patvirtinta**: akių ašys X ir Y, tekstūrų importas, „miniface“ failas. **Išbandyta, žaidime nepatikrinta**: likusi dalis. **Dar ne**: plaukų atspindėjimas.

## 14. Naujienos versijoje 0.68

- **Plaukų keitimas:** Perkelia kito veido plaukus (ir, jei nori, barzdą) ant tavo veido. Plaukų spalvą galima pasirinkti, taip pat laisvai spalvų parinktuvu. „Prieš / po“ perjungia vaizdą, o gerus nustatymus išsaugai kaip šabloną. Kai „Paimti donoro barzdą“ išjungta, neliks net pilnos barzdos.
- **Suderinti odą:** 3D darbo srityje yra mygtukas „Suderinti odą …“. Jis išlygina odos toną, blizgesį ir spalvą ant antakių ir vokų, parodo peržiūrą 3D galvoje ir įrašo rezultatą į kopiją.
- **Automatinis plaukų / barzdos pritaikymas:** Mygtukas „Pritaikyti automatiškai (1 spustelėjimas)“ nustato slankiklius už tave. Anuliuoti: Ctrl+Z.
- **Palyginimo vaizdas:** Nuotrauką ir veidą galima uždėti vieną ant kito arba šalia. Taip pat rodo kaip „prieš / po“, ką pakeitimas padarė veidui.
- **Oda iš nuotraukų:** Blizgesys ir oranžiniai atspalviai ant antakių ir vokų kuriant sušvelninami, o spalva suderinama su likusia oda.
- **Patikros būklė:** Žaidime patvirtinta: odos blizgesys ir spalva ant antakių ir vokų, plaukų keitimas su pilna barzda ir be jos. Tik išbandyta, žaidime nematyta: Suderinti odą, automatinis pritaikymas, palyginimo vaizdas, plaukų keitimo šablonai.

## 15. Naujienos versijoje 0.69

- **Atitikimas palyginimo rodinyje:** viena reikšmė rodo, kaip galva tinka nuotraukai; atskirai kaulų struktūra (skruostikauliai, kakta, smakras, nosies nugarėlė), veido trečdaliai ir simetrija.
- **Geriau tinkančios galvos paieška:** pirmiausia artimiausias odos tonas, tada forma. „Naudoti kaip bazinę galvą“ nustato ją naujų veidų pagrindu.
- **Nuotrauka į veidą:** atpažįstami ūsai ir barzdelė, oda gauna smulkių porų, blyškios antakiai sustiprėja. Barzdos spalva iš nuotraukos galioja tik donorams su sava barzdos tekstūra.
- **Patikros būsena:** žaidime matyta: galvos paieška su tinkamu odos tonu. Tik išbandyta: porai, antakiai, barzdos spalva, nauji matavimo taškai.

## 16. Nauja versijoje 0.69.1

- **Ryškesnis 3D vaizdas:** nustojus sukti, vaizdas fone dviem etapais perpiešiamas didesnis. Nustatymai → Našumas: pasirink „3D vaizdas“: Greitas, Subalansuotas arba Aukščiausia kokybė.
- **Vaizdo plokštė:** su paketu `moderngl` vaizdo plokštė padeda piešti 3D vaizdą; kitu atveju automatiškai naudojamas procesorius. Režimas „CPU“ ar „Energijos taupymas“ išjungia vaizdo plokštę.
- **Šukuosenų peržiūra:** 3D lange „Keisti plaukus“ pasirink kategoriją (Trumpi, Vidutiniai, Ilgi, Didelis tūris, Kuodas/ketera, Trumpai kirpti, Be plaukų, Barzda), pamatyk peržiūras ir uždėk šukuoseną ant veido. „Pridėti šukuosenų aplanką …“ užpildo kategorijas.
- **Pažanga ir OK:** kraunant peržiūras ir skaičiuojant šukuoseną, juosta lange ir 3D puslapio būsenos eilutėje rodo pažangą. „OK“ įrašo pasirinktą šukuoseną į kopiją ir uždaro langą; originalas nesikeičia.
- **Komanda veidų redaktoriuje:** kortelėje „Pagrindas“ įrašyk komandos ID ir pavadinimą ir spustelėk „Priimti“ – galioja pažymėtiems veidams. Lange „Ieškoti žaidėjo“ komanda yra šalia žaidėjo ID; dukart spustelėjus stulpelį „Komanda“ atsidaro „Priskirti komandą“.
- **Komandos ir pagalba 3D lange:** mygtukas „Pagalba ir komandos“ visada matomas. Įrašyk pvz. „šiltesnė oda“, „didesnės ausys“, „platesnė burna“, „akys arčiau“, „suderinti odą“ arba „keisti plaukus“. „Pritaikyti automatiškai“ veikia vienu spustelėjimu ir be pasirinkimo.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Pritaikyti odos toną nuotraukai** / **Sušvelninti antakius** (numatytai įjungta): sukūrus odos atspalvis pamatuojamas pagal nuotrauką ir pritaikomas, per tamsūs antakiai sušvelninami.
- **Sulyginti odą** / **Sulyginti paakius** (numatytai išjungta): kontrastingoms nuotraukoms; išlygina odos dėmes ir tamsius ratilus po akimis.
- **Barzda, plaukai, šviesa:** veidas gauna donoro pilną barzdą tik tada, kai ją rodo pati nuotrauka; ūsai ir smakro barzdelė paimami iš nuotraukos. Ilgi šviesūs plaukai nebetamsinami. Lyginant odą išlieka nuotraukos šviesa ir šešėliai.
- **Rinktis geriausią iš 8 šukuosenų (trunka ilgiau):** Su automatine šukuosena įrankis sukuria 8 variantus (apie 4 minutes veidui) ir palieka geriausią.
- **Palyginti variantus** – veido redaktoriuje: rodo visus variantus su pastabomis, kas skiriasi nuo nuotraukos. „Naudoti šį“ sukuria veidą iš naujo su ta šukuosena.

## 18. Naujienos 0.71 versijoje

- Automatiškai: ant bazinės galvos kaktos nupieštos plaukų sruogos pašalinamos. Šviesi blondinė spalva matuojama šviesiojoje plaukų dalyje.
- **Tikrinti kokybę** (Face Editor): parodo, ar failai pilni, kas skiriasi nuo nuotraukos ir ką galite padaryti. Išvaizdos žaidime nepatvirtina.
- Variantų lange pirmiausia rodoma jūsų nuotrauka palyginimui.

## 19. Naujienos 0.72 versijoje

- Šukuosenos parinkimas: donorai su nukarusiomis kasytėmis ar sruogomis atmetami, jei nuotraukoje jų nėra.

## 20. Naujienos 0.73 versijoje

- Su vaizdo plokšte 3D rodinys daug greitesnis ir sukant išlieka ryškus. Be jos veikia kaip anksčiau.

## 21. Naujienos 0.74 versijoje

- Po atnaujinimo langas parodo naujoves (anglų kalba); jį vėl atversite iš žinyno (F1). Ten mygtukas nukopijuoja sistemos duomenis pranešimui apie klaidą.

## 22. Naujienos 0.75 versijoje

- Puslapyje „Eksportas“ į žaidimą dabar diegia tik mygtukas „Įdiegti į žaidimą“: jis išsaugo keičiamus failus, leidžia atšaukti ir pasiūlo įrašyti trūkstamą eilutę į sider.ini.
- Pasikartojantys mygtukai pašalinti: naudokite šoninę juostą, antraštę ir F1.
- Atnaujinimų ieškoma ne dažniau kaip kas 12 valandų; nauja versija rodoma mygtuku apačioje dešinėje.
- Žemuose languose išdėstymas glaustesnis, kad reikėtų mažiau slinkti.

## 23. Naujienos 0.76 versijoje

- Veidų paketų langas iškart parodo išsaugotą sąrašą ir daug greičiau ieško pakeitimų. „Ieškoti naujų paketų dabar“ patikrina iš naujo, kai paprašote.

## 24. Naujienos 0.77 versijoje

- Nustatymuose dabar yra „Našumo profilis“. Automatinis pasirinkimas priderinamas prie jūsų kompiuterio; jei patys pakeisite 3D rodinį ar podėlį, jūsų reikšmės išliks. Sukurti veidai vienodi su bet kuriuo profiliu.

## 25. Naujienos 0.78 versijoje

- Mažuose ar padidinto mastelio ekranuose langai ir 3D įrankiai dabar telpa: mygtukai perkeliami į antrą eilutę, o aukštus stulpelius galima slinkti.

## 26. Naujienos 0.79 versijoje

- Po veiksmo būsenos juosta parodo, ar jis baigtas, ar nepavyko, o kai skaičiuojama – ir procentus. Diegiant į žaidimą rodoma eigos juosta.

## 27. Naujienos 0.80 versijoje

- Dialogai ir įrankių langai atsiveria ten, kur juos palikote; keičiamo dydžio langai išlaiko ir dydį.

## 28. Naujienos 0.81 versijoje

- „Face vienu paspaudimu“ (pradžios puslapis ir nuotraukų juosta): pasirinkite nuotraukas ir gaukite paruoštus veidus. Į žaidimą nieko neįdiegiama.
- Per tamsios ar šilto atspalvio nuotraukos ir ryškūs šešėliai vienoje veido pusėje išlyginami prieš nuskaitant spalvas; nuotraukos failas nekeičiamas.

## 29. Naujovės 0.82 versijoje

- 3D darbo srityje yra skirtukas „Hair Studio“: pasirinkite šukuoseną iš veidų bibliotekos, nustatykite spalvą, padėtį ir dydį, išsaugokite kaip šabloną ir įrašykite mygtuku „Įrašyti į kopiją“. Be vaizdo plokštės galva dabar sukasi daug sklandžiau.

## 30. Naujovės 0.83 versijoje

- Įjungus FLAME, šypsena ar pravira burna nuotraukoje iš dalies pašalinama iš galvos formos.

## 31. Naujovės 0.84 versijoje

- Žaidėjai geriau atpažįstami pagal failo pavadinimą. Būsenos stulpelis rodo neaiškius ir dviprasmiškus atitikmenis; dukart spustelėję pasirinkite žaidėją, programa tai įsimins. Su „Sava šukuosena iš facepack“ naudojama to žaidėjo veido šukuosena, jei ji tinkama. Ji gali būti senesnė už jūsų nuotrauką.

## 32. Naujovės 0.85 versijoje

- Paketinis režimas: poaplankiai yra komandos. Peržiūra parodo, kas bus sukurta; galite priskirti komandas, neįtraukti nuotraukų ir pasirinkti žaidėjus. Veidai keliauja į išvestis/komanda/ID; esami praleidžiami. 3D: skirtuke „Kamera“ yra slankikliai ir klavišų sąrašas.
- Skirtuke „Kamera“: laisvai sukite šviesą (medžiagos peržiūra), rodykite nuotrauką kampe arba rodinyje „Priekis“ uždėkite ją pusiau permatomai ant galvos.

## 33. Naujovės 0.86 versijoje

- Paketo peržiūra rodo kiekvienos nuotraukos patikrą, o po paketo pateikiama ataskaita (įrašoma ir tekstiniu failu). Skirtuke „Kamera“ šoniniam rodiniui galite pasirinkti šoninę nuotrauką ir sulygiuoti ją keturiais slankikliais.

## 34. Naujovės 0.87 versijoje

- Lygų aplankai: lyga/komanda/nuotrauka. Peržiūroje galite pakeisti nuotrauką, o iš ataskaitos iš naujo sukurti nepavykusius. 3D „Prieš | Po“ rodo abi būsenas, o šoninę nuotrauką galima vilkti pele.

## 35. Naujovės 0.87.1 versijoje

- Nuotraukos patikros priežastys rodomos jūsų kalba. Šviesos sąraše matyti „Sava šviesa“, per „Kita nuotrauka“ pasirinktas vaizdas įsimenamas prie veido, o klavišų sąraše atskirti pasukimas ir pakreipimas.

## 36. Naujovės 0.88 versijoje

- **Tema:** Grafitas (tamsi premium).
- **3D Workspace:** Didelis vaizdas (F), Į veidą (G).
- **Nuotraukos įrankiai:** Veidrodis, Ištiesinti, Apkirpti (nubrėžkite rėmelį), Šviesumas, Kontrastas, Ryškumas; Pataisyti akis ir burną. Išsaugoma kopija; originalas nekeičiamas.
- **Pauzė:** Pristabdyta. „Tęsti“ kuria kitą veidą.
- **Tikrinti minifaces:** Be miniface; Tas pats paveikslas keliems žaidėjams.
- **Palyginti veidus:** Pasirinkite nuo dviejų iki keturių veidų.
- **Ištekliai:** Dešinysis spustelėjimas: mėgstamas. Nutempkite plytelę ant peržiūros ar „Face Editor“, kad panaudotumėte.

## 37. Naujovės 0.89 versijoje

- **Hair Studio:** Naujos šukuosenų kategorijos: Crew Cut, French Crop, Textured Crop, Sklastymas per vidurį, Šoninis sklastymas, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Garbanoti, Banguoti.
- Priskyrimas: spustelėk šukuoseną ir pasirink lauke „Sava kategorija“. Naujos kategorijos tuščios, kol nepriskiri; po vieną šukuosenai. Jos galioja ir išteklių naršyklėje bei keičiant plaukus.
- Trumpi, vidutinio ilgio ir ilgi dabar nustatomi pagal plaukų ilgį; barzda neskaičiuojama. Išteklių naršyklėje vieną kartą iš naujo nuskaityk biblioteką.
- „Trumpai kirpti“ vėl randa šukuosenas, taip pat kuriant iš nuotraukų.
- **Šukuosenų biblioteka:** Kategorijos kairėje, šukuosenos ant neutralios galvos, vaizdas iš priekio ar iš nugaros, trys dydžiai. Vienas spustelėjimas parodo šukuoseną ant tavo veido; įrašoma tik į kopiją.
- Plaukų keitimas: kai kuriose ilgaplaukėse galvose po trumpos šukuosenos sprande nebelieka lopo.
- Daug šukuosenų dabar iš anksto surūšiuota pagal stilių (pasiūlymas pagal paveikslėlius). Jūsų pasirinkimas visada viršesnis.
- Tuščios kategorijos neberodomos.
- Fone vykstantis paketų patikrinimas nebegrąžina į 1 puslapį, jei niekas nepasikeitė.
- Bibliotekos nuskaitymas dabar matomas ir pagrindinio lango apačioje.
- Klaustukas po paveikslėliu stiliaus kategorijoje reiškia, kad stilius tik pasiūlytas.
- Plaukų redaktorius Hair Studio: filtruoja esamas šukuosenas pagal ilgį, tekstūrą, apimtį, sklastymą ir šonus.

## 38. Naujovės 0.90 versijoje

- **⚡ Face vienu paspaudimu …** ◀
- **Face Editor:** Pridėti nuotraukų ▾ · Taisyti nuotrauką ▾
- **Pagrindinis langas:** Automatinis (ekranas) ⛶
- **Nuotrauka šalia** → 3D Workspace
- **Raukšlės / amžius**, ir kaip reljefas (patikrinti žaidime) → Suderinti odą
- **Pipetė: odos tonas iš paveikslo …** → Suderinti odą
- **Atspindėti šukuoseną** → Šukuosenų biblioteka
- **Trinti peržiūras** → Našumas ir aparatinė įranga
- **Importuoti veidų paketą iš ZIP …**
- **Įklijuoti paveikslą iš iškarpinės (Ctrl+V)**
- **Taisyti programoje Blender:** Blender atsidaro su veidu ir plaukais. Formuokite ir įrašykite Ctrl+S. Taškų nepridėkite ir netrinkite.
- **Taisyti programoje Blender:** Neperkelta – veidas lieka toks pat: Trūksta objekto arba jis pervadintas; Pakeisti paviršiai arba taškų tvarka. Veidas per tą laiką pasikeitė. Atverkite jį Blender iš naujo.
- **+1:** Ta pati šukuosena ir
- **Netinka kaip šukuosena:** Šis filtras skiltyje „Assets“ rodo šiuos veidus; spustelėkite veidą, kad pamatytumėte priežastį.
- Kai kurios galvos sudarytos kitaip nei kitos. Jei galvos oda netinka, šukuosena nesiūloma; filtras nurodo priežastį.
- **Susieti šukuosenų biblioteką:** Failai lieka savo vietoje; niekas nekopijuojama.
- **Pašalinti galvajuostę:** Kai šukuoseną parenka pati programa, ji ją apverčia pagal nuotrauką ir praleidžia galvajuostę.
- **Tik ūsai:** Perimant barzdą galima paimti tik ūsus arba tik smakro ir skruostų barzdą (tik barzdoms su atskiromis 3D dalimis).
- **Šablonai (pridėtas):** Pridėtuose šablonuose yra tik skaičiai, ne šukuosena. Jei originalo nėra, parenkama panašiausia iš jūsų aplankų arba jokia, jei niekas netinka. Pirma paieška gali užtrukti kelias minutes.
- Plaukų modelyje esančios akių dalys keičiant praleidžiamos. Veidas išlaiko savo akis.
- **Prieš ir po greta:** Šukuosenų bibliotekoje rodyklių klavišais galima pereiti per šukuosenas.
- **Įrašymas be nuostolių:** įrašant tekstūrą iš naujo apskaičiuojami tik pakeisti 4×4 blokai; visa kita lieka nepakeista.
- Prieš įrašant tekstūrą programa parodo formatą, skiriamąją gebą, failo dydį ir pakeisto ploto dalį.
- Tekstūrų studijoje UV linijos rodo, kur modeliai yra tekstūroje ir kiek trikampių yra už jos ribų.
- Sluoksnių studija įsimena sluoksnius pagal veidą ir tekstūrą ir kitą kartą juos vėl parodo; facepack lieka nepakeistas.
- **Ryškus vaizdas:** Įsigalioja nuo kito paleidimo. Kai Windows mastelis 125 ar 150 %, tekstas tampa ryškus; paveikslėliai atrodo santykinai mažesni.
- Kai vienu metu vyksta kelios užduotys, poraštėje rodoma kiekviena; sustabdyti galima veidų kūrimą.
- **Po to išjungti kompiuterį:** žymimasis langelis šalia stabdymo mygtuko. Sukūrus kompiuteris išsijungia po 60 sekundžių atgalinio skaičiavimo; „Neišjungti“ atšaukia. Sustabdžius lieka įjungtas. Kiekvieno paleidimo metu langelis nepažymėtas.
- Paketinis režimas → **Visa komanda**
- **Keli aplankai:** Po pirmojo aplanko „Visa komanda“ paklausia, ar pridėti dar vieną. Kai aplankų keli, aplankas be poaplankių yra atskira komanda aplanko pavadinimu.
- **Keli veidai vienu metu:** Kuriant kelis veidus, vienu metu sukuriama iki 4, jei leidžia atmintis ir procesorius. Ne su „geriausia iš 8“, energijos taupymu ar projektuose.
- **Klubo aplankas:** Veidas su komanda (įveskite komandos ID/pavadinimą, „Naudoti“) kuriamas aplanke `išvestis\<pavadinimas>`, kitaip tiesiai į išvestį. Jau sukurti neperkeliami.
- **Komandos paveikslai:** Po „Visa komanda“ komandos aplanke yra `Screenshots` su kiekvieno žaidėjo paveikslu ir `squad_overview.png` su visais (reikia atvaizduoti rezultatą).
- **Šukuosenos parinkimas:** Galvos apsaugos ir plaukų juostos nebeparenkamos automatiškai; dredai ir kasytės – tik kai niekas kitas netinka arba juos turi paties žaidėjo galva. Šukuosenų lange gali pasirinkti bet kurią.
- **Akys:** Derinant galvą prie nuotraukos abi akys lieka vienodu atstumu nuo vidurio, tame pačiame aukštyje ir gylyje, kad žaidėjas žaidime nežvairuotų. Anksčiau sukurtus veidus sukurk iš naujo.
- **Kokybės ataskaita:** Skiltyje „Eksportas“ „Kokybės ataskaita“ tikrina pažymėtus (kitaip visus) veidus: failus, tekstūras, miniveidus, neatitikimus nuotraukai, komandas ir eksporto vietą. Keičiama tik tai, ką spustelite.
- **Kas turi likti komandos aplanke?** Paleisdami „Visa komanda“ pasirenkate, kas lieka aplanke be žaidėjų aplankų ir „Screenshots“. Trinama tik po visiškai sėkmingo sukūrimo.
- „Kokybės ataskaita“ tikrina ir tinklus bei akis, 3D apibraukia akis ir plaukus ir pataiso akis su kopija. Prieš eksportą klaidos parodomos dar kartą.
- Barzda iš kito donoro (ID, tuščia = nėra) („Pasirinkti barzdą pagal paveikslą“) Ūsai · Barzdelė · Pilna barzda: „Ieškoti visur“. „Pagal nuotrauką“. Visa barzda / Tik ūsai / Tik smakras ir skruostai.
- Atitikimas nuotraukai: 0–100 iš 100.
- Pagerinti automatiškai (kelios min.).
- **Sudėties apžvalga:** Spustelėkite veidą, kad atvertumėte rengyklę. Taisytini rodomi pirmi.
- **Spragų paieška:** CSV sąrašas su vardu arba ID, komanda ir, jei norite, įvertinimu. Be ID vardo ieškoma Player.bin. Dukart spustelėjus atveriama vaizdų paieška.
- **Kurti veidų paketą:** ZIP faile yra žaidimo failai, mini veidai, paveikslėlis, žaidėjų sąrašas ir instrukcija vokiečių bei anglų kalbomis. Nuotraukų nėra.
- **Perimti komandas**
- **Daugiau nuotraukų:** Dvi–keturios nuotraukos iš priekio pagerina galvos formą. Visose turi būti tas pats žaidėjas.
