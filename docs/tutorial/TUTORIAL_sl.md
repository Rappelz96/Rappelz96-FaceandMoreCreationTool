# Rappelz96 FaceandMore CreationTool – Navodila za začetnike

> Prevod je naredil asistent, izvorni govorci ga niso preverili. Predloga: [TUTORIAL_en.md](TUTORIAL_en.md). Opisana različica: **0.66.0b1 (beta)**.

Program iz fotografij ustvarja obraze za PES 2021 / Football Life (Windows).

> **Pomembno**: potrebujete **lastne mape z obrazi PES** (obrazi in pričeske). Datotek igre, `Player.bin` in fotografij ni v paketu. Program **se mape igre nikoli ne dotakne**: dokončane obraze kopirate sami. Najprej naredite varnostno kopijo.

## 1. Namestitev
1. Prenesite celoten paket za Windows v razdelku **Releases** na GitHubu in razpakirajte **celotno mapo** na mesto, kamor smete pisati (ne v «Program Files»).
2. Zaženite `Rappelz96-FaceandMoreCreationTool.exe` ali `Start_FaceForge.bat`. Pythona ni treba nameščati.
3. Za vsako novo beto uporabite **novo mapo**.

## 2. Prvi zagon
Odprite **Nastavitve**; čarovnik vodi korak za korakom: mape z obrazi, **izhodna mapa**, `Player.bin` (neobvezno), paketi obrazov (več ko jih je, boljši so predlogi), zmogljivost (CPU/GPU), jezik in tema (tudi **Cyber Blue**). **Začetna stran** prikazuje zadnje obraze in projekte, zadnje izvoze in diagnostiko.

## 3. Izdelava obraza iz fotografije
1. Stran **Fotografije**: povlecite fotografije na seznam.
2. Vnesite **ID igralca** (ime mape) in ime.
3. Dobra fotografija: naravnost spredaj, enakomerna svetloba, velik obraz, zaprta usta. Pomagajo tudi profilne fotografije.
4. **Pomožne črte** čez fotografijo: oval, črta oči, srednja os, tretjine; prikazan je nagib.
5. Zaženite **Ustvari** ali **Ustvari vse**; vidna sta napredek in preostali čas.
6. Na koncu seznam **opozoril** (odprta usta, negotova pričeska …) pokaže, kaj se še ne ujema s fotografijo.
Obrazi so v izhodni mapi (ena mapa na ID). **Preberi izhodno mapo …** jih vrne na seznam.

## 4. Naknadna obdelava (urejevalnik)
Desni klik na obrazu → naknadna obdelava. Drsniki za **barvo** in **obliko**; **prej/potem**; vrednosti so **vedno absolutne glede na original** (nič se ne seštevа; vse na nič = original). Ponovno uporabni **profili**; **Uporabi profil za izbrano …** (desni klik, več obrazov) z napredkom, poročilom in **Razveljavi**. Čopič za retuširanje, samodejni popravek madežev, izenačitev tona kože. Po spremembi oblike preverite **oči**.

## 5. 3D okno
Leva tipka: vrtenje; desna: premik; kolešček: povečava. Pogledi (spredaj/levo/desno/zgoraj) zgoraj desno, orodna vrstica spodaj. Polje primerjave kaže shranjeno stanje. Deli posebej (lasišče, lasje, brada). **Prilagodi lase / brado**: majhni, omejeni popravki (±5 mm, 95–105 %, ±5°). Kiparski čopič: **Shrani kopijo**; originala ne prepiše.

## 6. Oči
**Višina (X)**: pozitivno = **navzgor**; **globina (Y)**: pozitivno = **nazaj** – *potrjeno v igri*. **Razmik (Z)**: nasprotno za vsako oko – *sklepano iz slik*. Korak 0,005 je že dobro viden; poveži, zrcali, povprečje, razveljavi/uveljavi (Ctrl+Z / Ctrl+Y), diagnostika in okno **3D pogled** s petimi pogledi. Pred shranjevanjem se naredi varnostna kopija `face.fpk`.

## 7. Studio tekstur
Seznam tekstur, trak sličic, kanali RGBA/RGB/R/G/B/A surovo (brez razlage), drsnik prej/potem, **izvoz PNG** in **uvoz PNG v kopijo** (samo enaka velikost; original ostane nedotaknjen). *Potrjeno v igri: uvožena tekstura se pojavi.* Ponovno pisanje doda rahel šum stiskanja.

## 8. Studio minifaceov
Miniface je majhna slika igralca (postava, kartica igralca). Izberite fotografijo, nastavite povečavo in zamik ter shranite `player_<ID>.dds` (256×256, DXT5); stara datoteka postane `.backup`. *Format, pot in prosojnost potrjeni v igri.* V modu: `common\render\symbol\player\<ID>.dds`.

## 9. Viri, projekti, ekipe
**Viri**: brskanje po obrazih in pričeskah (iskanje, kategorije, barvni filter, priljubljeni). **Projekti**: shranjevanje z različicami, arhivi. **Dodeli ekipo …**: ID in ime vpišete sami; pri izvozu lahko nastane mapa na ekipo.

## 10. Izvoz
Mapa ali ZIP, z razporeditvijo (A–D). Pred vsakim izvozom **preverjanje** išče poškodovane obraze, manjkajoče teksture, podvojene ali neveljavne ID-je in obstoječe cilje: **napake** ustavijo, **opozorila** vprašajo; zamenjani cilj ostane kot mapa `.backup`. Nato **vi** mapo kopirate v mod igre, npr. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, in znova odprete zaslon igralca.

## 11. Posodobitve
**Nastavitve → Posodobitve**: iskanje, namestitev s spleta ali iz ZIP-a; varnostna kopija pred namestitvijo, možna obnovitev. To je beta: pomembne obraze shranite posebej.

## 12. Ko kaj ne deluje
Obraz ≠ fotografija: preberite opozorila, boljša fotografija, popravek v urejevalniku. Madeži: samodejni popravek/čopič. Pričeska: druga izbira v Virih. Oči: majhni koraki + 3D pogled. Izvoz ustavljen: rešite seznam preverjanja. V igri se nič ne spremeni: prava mapa moda? pravi ID? Znova odprite zaslon igralca.

## 13. Kaj je preverjeno v igri (0.66.0b1, en obraz)
**Potrjeno**: osi oči X in Y, uvoz tekstur, datoteka miniface. **Preizkušeno, v igri nepreverjeno**: ostalo. **Še ne**: zrcaljenje las.
