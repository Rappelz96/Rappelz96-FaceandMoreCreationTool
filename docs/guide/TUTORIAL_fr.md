# Rappelz96 FaceandMore CreationTool – Tutoriel pour débutants

> Traduction réalisée par l'assistant, non relue par un locuteur natif. Version de référence : [TUTORIAL_en.md](TUTORIAL_en.md). État décrit : **0.69.0 (bêta)**.

Le programme crée à partir de photos des visages pour PES 2021 / Football Life (Windows).

> **Important** : il faut **vos propres dossiers de visages PES** (visages et coiffures). Les fichiers du jeu, `Player.bin` et les photos ne sont pas fournis. Le programme **ne touche jamais au dossier du jeu** : vous y copiez vous-même les visages terminés. Faites d'abord une sauvegarde.

## 1. Installation
1. Téléchargez le paquet Windows complet sous **Releases** sur GitHub et extrayez **tout le dossier** dans un emplacement accessible en écriture (pas « Program Files »).
2. Lancez `Rappelz96-FaceandMoreCreationTool.exe` ou `Start_FaceForge.bat`. Python n'est pas nécessaire.
3. Pour une nouvelle bêta, utilisez un **nouveau dossier**.

## 2. Premier démarrage
Ouvrez **Paramètres** ; l'assistant guide pas à pas : dossiers de visages, **dossier de sortie**, `Player.bin` (facultatif), packs de visages (plus il y en a, meilleures sont les suggestions), performance (CPU/GPU), langue et thème (dont **Cyber Blue**). La **page d'accueil** montre les derniers visages, projets et exports ainsi qu'un diagnostic.

## 3. Créer un visage à partir d'une photo
1. Page **Photos** : glissez vos photos dans la liste.
2. Saisissez l'**ID du joueur** (nom du dossier) et le nom.
3. Bonne photo : de face, éclairage uniforme, visage grand, bouche fermée. Des photos de profil aident.
4. **Guides** sur la photo : ovale, ligne des yeux, axe central, tiers ; l'inclinaison est affichée.
5. Lancez **Créer** ou **Tout créer** ; progression et temps restant sont affichés. Après le premier visage terminé, le temps restant devient plus précis ; le programme retient la durée par visage.
6. À la fin, la liste d'**avertissements** (bouche ouverte, coiffure incertaine…) indique ce qui ne correspond pas encore à la photo.
Les visages sont dans le dossier de sortie (un dossier par ID). **Relire le dossier de sortie …** les remet dans la liste.

## 4. Retouche (éditeur)
Clic droit sur un visage → retouche. Curseurs de **couleur** et de **forme** ; **avant/après** ; les valeurs sont **toujours absolues depuis l'original** (rien ne s'additionne, tout à zéro = retour à l'original). **Profils** réutilisables ; **Appliquer le profil à la sélection …** (clic droit, plusieurs visages) avec progression, rapport et **Annuler**. Pinceau de retouche, correction automatique des taches, uniformisation du teint. Vérifiez les **yeux** après un changement de forme.

## 5. Fenêtre 3D
Bouton gauche : tourner ; droit : déplacer ; molette : zoom. Vues (face/gauche/droite/dessus) en haut à droite, barre d'outils en bas. Case de comparaison = état enregistré. Parties séparées (cuir chevelu, cheveux, barbe). **Ajuster cheveux / barbe** : petites corrections limitées (±5 mm, 95–105 %, ±5°). Pinceau de sculpture : **Enregistrer une copie** ; l'original n'est pas écrasé.

## 6. Les yeux
**Hauteur (X)** : positif = **haut** ; **profondeur (Y)** : positif = **vers l'arrière** – *confirmés dans le jeu*. **Écart (Z)** : en sens inverse pour chaque œil – *déduit d'images*. Pas de 0,005 déjà bien visible ; lier, miroir, moyenne, annuler/rétablir (Ctrl+Z / Ctrl+Y), diagnostic, fenêtre **vue 3D** à cinq vues. Une sauvegarde de `face.fpk` est faite avant l'enregistrement.

## 7. Studio de textures
Liste des textures, bandeau de miniatures, canaux RGBA/RGB/R/G/B/A bruts (sans interprétation), curseur avant/après, **export PNG** et **import PNG dans une copie** (même taille seulement ; l'original reste intact). *Confirmé dans le jeu : une texture importée apparaît.* Le réencodage ajoute un léger bruit de compression.

## 8. Studio de miniface
Le miniface est la petite image du joueur (composition, fiche joueur). Choisissez une photo, réglez zoom et décalage, enregistrez `player_<ID>.dds` (256×256, DXT5) ; l'ancien est sauvegardé en `.backup`. *Format, chemin et transparence confirmés dans le jeu.* Dans un mod : `common\render\symbol\player\<ID>.dds`.

## 9. Assets, projets, équipes
**Assets** : parcourir visages et coiffures (recherche, catégories, filtre de couleur, favoris). **Projets** : sauvegarde avec versions, archives. **Attribuer une équipe …** : ID et nom saisis par vous ; à l'export, un dossier par équipe possible.

## 10. Export
Dossier ou ZIP, avec une disposition (A à D). Avant chaque export, la **vérification** contrôle visages cassés, textures manquantes, ID en double ou invalides et cibles existantes : les **erreurs** bloquent, les **remarques** demandent confirmation ; une cible remplacée est conservée en dossier `.backup`. Ensuite, **vous** copiez le dossier dans le mod du jeu, p. ex. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, puis quittez et rouvrez l'écran du joueur.

## 11. Mises à jour
**Paramètres → Mises à jour** : rechercher, installer depuis le web ou un ZIP ; sauvegarde avant installation, restauration possible. C'est une bêta : sauvegardez vos visages importants.

## 12. En cas de problème
Visage ≠ photo : lisez les avertissements, meilleure photo, corrigez dans l'éditeur. Taches : correction automatique/pinceau. Coiffure : autre choix dans Assets. Yeux : petits pas + vue 3D. Export bloqué : traitez la liste de vérification. Rien ne change dans le jeu : bon dossier de mod ? bon ID ? rouvrir l'écran du joueur.

## 13. Ce qui est vérifié dans le jeu (0.69.0, un visage)
**Confirmé** : axes des yeux X et Y, import de texture, fichier miniface. **Testé, non vérifié dans le jeu** : le reste. **Pas encore** : miroir des cheveux.

## 14. Nouveautés de la version 0.68

- **Échange de cheveux:** Transfère les cheveux (et, si tu veux, la barbe) d’un autre visage sur le tien. La couleur des cheveux se choisit, aussi librement avec le sélecteur de couleur. « Avant / après » bascule l’affichage et les bons réglages se gardent comme préréglage. Avec « Prendre la barbe du donneur » désactivé, même une barbe complète reste absente.
- **Harmoniser la peau:** Dans l’espace de travail 3D, le bouton « Harmoniser la peau … » uniformise le teint, le brillant et la couleur des sourcils et paupières, montre un aperçu sur la tête 3D et écrit le résultat dans une copie.
- **Ajustement automatique cheveux / barbe:** Le bouton « Ajuster automatiquement (1 clic) » règle les curseurs à ta place. Annuler avec Ctrl+Z.
- **Vue de comparaison:** La photo et le visage peuvent être superposés ou placés côte à côte. Elle montre aussi, en avant / après, ce qu’une modification a changé sur le visage.
- **Peau issue de photos:** Le brillant et les tons orangés sur les sourcils et paupières sont atténués à la création, et la couleur est accordée au reste de la peau.
- **État des vérifications:** Confirmé dans le jeu : brillant et couleur de la peau aux sourcils et paupières, échange de cheveux avec et sans barbe complète. Seulement testé, pas vu dans le jeu : Harmoniser la peau, ajustement automatique, vue de comparaison, préréglages de l’échange de cheveux.

## 15. Nouveautés de la version 0.69

- **Ajustement dans la vue de comparaison :** une valeur indique à quel point la tête correspond à la photo ; à part, la structure osseuse (pommettes, front, menton, arête du nez), les tiers du visage et la symétrie.
- **Chercher une tête mieux adaptée :** d’abord le ton de peau le plus proche, puis la forme. « Utiliser comme tête de base » la définit comme base pour de nouveaux visages.
- **Photo vers visage :** moustache et barbiche sont reconnues, la peau reçoit de fins pores, les sourcils pâles sont renforcés. La couleur de barbe de la photo ne s’applique qu’aux donneurs ayant leur propre texture de barbe.
- **État des vérifications :** vu dans le jeu : recherche de tête avec un ton de peau adapté. Seulement testé : pores, sourcils, couleur de barbe, nouveaux points de mesure.

## 16. Nouveautés de la version 0.69.1

- **Vue 3D plus nette :** quand vous arrêtez de tourner, l’image est recalculée en arrière-plan en deux étapes, plus grande. Dans Paramètres → Performances, choisissez « Vue 3D » : Rapide, Équilibrée ou Qualité maximale.
- **Carte graphique :** avec le paquet `moderngl`, la carte graphique aide à dessiner l’image 3D ; sinon le processeur est utilisé automatiquement. Le mode « CPU » ou « Économie d’énergie » désactive la carte graphique.
- **Aperçu des coiffures :** dans la fenêtre 3D « Changer les cheveux », choisissez une catégorie (Courts, Mi-longs, Longs, Beaucoup de volume, Queue/chignon, Rasés, Sans cheveux, Barbe), regardez les aperçus et posez une coiffure sur votre visage. « Ajouter un dossier de coiffures … » remplit les catégories.
- **Progression et OK :** pendant le chargement des aperçus et le calcul d’une coiffure, une barre dans la fenêtre et dans la barre d’état de la page 3D montre l’avancement. « OK » écrit la coiffure choisie dans une copie et ferme la fenêtre ; l’original reste inchangé.
- **Équipe dans l’éditeur de visages :** dans la carte « Base », saisissez l’ID et le nom de l’équipe puis cliquez sur « Prendre » – cela s’applique aux visages sélectionnés. Dans « Chercher un joueur », l’équipe est à côté de l’ID ; un double-clic sur la colonne « Équipe » ouvre « Attribuer une équipe ».
- **Commandes et aide dans la fenêtre 3D :** le bouton « Aide et commandes » est toujours visible. Tapez par ex. « peau plus chaude », « oreilles plus grandes », « bouche plus large », « yeux plus proches », « accorder la peau » ou « changer les cheveux ». « Ajuster automatiquement » fonctionne en un clic, même sans sélection.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Ajuster le teint à la photo** / **Atténuer les sourcils** (activé par défaut) : après la création, le teint est mesuré par rapport à la photo et ajusté, les sourcils trop foncés sont adoucis.
- **Lisser la peau** / **Atténuer les cernes** (désactivé par défaut) : pour les photos très contrastées ; lisse les taches de la peau et les cernes foncés.
- **Barbe, cheveux, lumière :** le visage ne reçoit la barbe complète du donneur que si la photo en montre une ; moustache et bouc viennent de la photo. Les longs cheveux clairs ne sont plus assombris. L’harmonisation du teint conserve la lumière et les ombres de la photo.
- **Choisir la meilleure de 8 coiffures (plus long):** Avec la coiffure automatique, l’outil crée 8 variantes (environ 4 minutes par visage) et garde la meilleure.
- **Comparer les variantes** – dans l’éditeur de visage : montre toutes les variantes avec ce qui diffère de la photo. « Prendre celle-ci » recrée le visage avec cette coiffure.

## 18. Nouveautés de la version 0.71

- Automatique : les mèches peintes sur le front de la tête de base sont supprimées. Le blond clair est mesuré sur la partie claire des cheveux.
- **Vérifier la qualité** (Face Editor): indique si les fichiers sont complets, ce qui diffère de la photo et ce que vous pouvez faire. Il ne confirme pas l'apparence en jeu.
- La fenêtre des variantes affiche d'abord votre photo pour comparer.

## 19. Nouveautés de la version 0.72

- Choix de la coiffure : les donneurs avec des tresses ou des mèches pendantes sont écartés si votre photo n'en montre pas.

## 20. Nouveautés de la version 0.73

- Avec une carte graphique, la vue 3D est bien plus rapide et reste nette pendant la rotation. Sans carte, elle fonctionne comme avant.

## 21. Nouveautés de la version 0.74

- Après une mise à jour, une fenêtre présente les nouveautés (en anglais) ; on la rouvre depuis l’aide (F1). Un bouton y copie les infos système pour les rapports de bogue.

## 22. Nouveautés de la version 0.75

- Sur la page « Exportation », seul le bouton « Installer dans le jeu » installe désormais dans le jeu : il sauvegarde ce qui est remplacé, peut annuler et propose d’ajouter la ligne manquante dans sider.ini.
- Les boutons en double ont disparu : utilisez la barre latérale, l’en-tête et F1.
- Les mises à jour sont recherchées au plus toutes les 12 heures ; une nouvelle version apparaît sous forme de bouton en bas à droite.
- Dans les fenêtres peu hautes, la mise en page est plus dense pour moins faire défiler.

## 23. Nouveautés de la version 0.76

- La fenêtre des packs de visages affiche aussitôt la liste enregistrée et recherche les changements bien plus vite. « Chercher de nouveaux packs » relance la vérification à la demande.

## 24. Nouveautés de la version 0.77

- Les réglages proposent maintenant un « Profil de performance ». Le choix automatique suit votre PC ; si vous modifiez vous-même la vue 3D ou le cache, vos valeurs sont conservées. Les visages créés sont identiques avec chaque profil.

## 25. Nouveautés de la version 0.78

- Sur les petits écrans ou agrandis, les fenêtres et les outils 3D tiennent désormais : les boutons passent sur une deuxième ligne et les colonnes hautes défilent.

## 26. Nouveautés de la version 0.79

- Après une action, la barre d’état indique si elle a réussi ou échoué, avec un pourcentage quand on peut compter. L’installation dans le jeu a une barre de progression.

## 27. Nouveautés de la version 0.80

- Les dialogues et fenêtres d’outils s’ouvrent là où vous les avez laissés ; ceux qui sont redimensionnables gardent aussi leur taille.

## 28. Nouveautés de la version 0.81

- « Face en 1 clic » (page d’accueil et barre des photos) : choisissez des photos et obtenez les visages terminés. Rien n’est installé dans le jeu.
- Les photos trop sombres ou à dominante chaude et les ombres dures d’un côté du visage sont corrigées avant la lecture des couleurs ; votre fichier photo n’est pas modifié.

## 29. Nouveautés de la version 0.82

- L’espace 3D a un onglet « Hair Studio » : choisissez une coiffure de votre bibliothèque de visages, réglez couleur, position et taille, gardez-la comme modèle et enregistrez avec « Écrire dans une copie ». Sans carte graphique, la tête tourne désormais bien plus fluidement.

## 30. Nouveautés de la version 0.83

- Avec l’option FLAME, un sourire ou une bouche ouverte sur la photo est en partie retiré de la forme de la tête.

## 31. Nouveautés de la version 0.84

- Les joueurs sont mieux reconnus d'après le nom du fichier. La colonne d'état signale les résultats incertains ou ambigus ; double-cliquez pour choisir le joueur, le programme s'en souvient. Avec « Coiffure du joueur depuis le facepack », la coiffure de son visage est reprise si elle est utilisable. Elle peut être plus ancienne que votre photo.

## 32. Nouveautés de la version 0.85

- Mode par lot : les sous-dossiers sont des équipes. Un aperçu montre ce qui sera créé ; vous pouvez affecter des équipes, exclure des photos et choisir des joueurs. Les visages vont dans sortie/équipe/ID ; ceux qui existent sont ignorés. 3D : l'onglet « Caméra » propose des curseurs et la liste des touches.
- Dans l'onglet « Caméra » : orientez librement la lumière (aperçu matériau), affichez la photo dans le coin ou superposez-la en transparence sur la tête en vue « Face ».

## 33. Nouveautés de la version 0.86

- L'aperçu du lot montre le contrôle de chaque photo et un rapport suit le lot (aussi enregistré en fichier texte). Dans l'onglet « Caméra », vous pouvez choisir une photo de côté pour une vue de côté et l'ajuster avec quatre curseurs.

## 34. Nouveautés de la version 0.87

- Dossiers de ligue : ligue/équipe/photo. Vous pouvez remplacer une photo dans l'aperçu et recréer les échecs depuis le rapport. En 3D, « Avant | Après » montre les deux états et la photo de côté se déplace à la souris.

## 35. Nouveautés de la version 0.87.1

- Les raisons du contrôle photo s'affichent dans votre langue. La liste d'éclairage indique « Lumière personnalisée », la photo choisie via « Autre photo » est mémorisée avec le visage et la liste des touches distingue rotation et inclinaison.

## 36. Nouveautés de la version 0.88

- **Thème:** Graphite (sombre premium).
- **3D Workspace:** Grande vue (F), Sur le visage (G).
- **Outils photo:** Miroir, Redresser, Recadrer (tracez un cadre), Luminosité, Contraste, Netteté; Corriger les yeux et la bouche. Une copie est enregistrée ; l’original reste intact.
- **Pause:** En pause. « Reprendre » crée le visage suivant.
- **Vérifier les minifaces:** Sans miniface; Même image pour plusieurs joueurs.
- **Comparer les visages:** Sélectionnez deux à quatre visages.
- **Ressources:** Clic droit : favori. Faites glisser une vignette sur l’aperçu ou sur « Face Editor » pour l’utiliser.

## 37. Nouveautés de la version 0.89

- **Hair Studio:** Nouvelles catégories de coiffures: Crew Cut, French Crop, Textured Crop, Raie au milieu, Raie sur le côté, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Bouclée, Ondulée.
- Pour attribuer : clique sur une coiffure et choisis sous « Catégorie personnelle ». Les nouvelles catégories restent vides tant que tu n’attribues rien ; une par coiffure. Elles valent aussi dans l’explorateur d’assets et pour changer les cheveux.
- Court, mi-long et long sont désormais définis par la longueur des cheveux ; la barbe ne compte pas. Relis une fois la bibliothèque dans l’explorateur d’assets.
- « Très courte » trouve de nouveau des coiffures, aussi lors de la création à partir de photos.
- **Bibliothèque de coiffures:** Catégories à gauche, coiffures sur une tête neutre, vue de face ou de dos, trois tailles. Un clic montre la coiffure sur ton visage ; l’écriture ne se fait que dans une copie.
- Changement de cheveux : certaines têtes aux cheveux longs ne gardent plus de plaque sur la nuque après une coupe courte.
- De nombreuses coiffures sont désormais prétriées par style (suggestion estimée d’après des images). Votre choix reste prioritaire.
- Les catégories vides ne sont plus affichées.
- La vérification des packs en arrière-plan ne revient plus à la page 1 quand rien n’a changé.
- La lecture de la bibliothèque s’affiche désormais aussi en bas de la fenêtre principale.
- Dans une catégorie de style, un « ? » sous l’image indique que ce n’est qu’une suggestion.
- Éditeur de cheveux dans le Hair Studio : filtre les coiffures existantes par longueur, texture, volume, raie et côtés.

## 38. Nouveautés de la version 0.90

- **⚡ Face en 1 clic …** ◀
- **Face Editor:** Ajouter des photos ▾ · Modifier la photo ▾
- **Fenêtre principale:** Automatique (écran) ⛶
- **Photo à côté** → 3D Workspace
- **Rides / âge**, aussi en relief (à vérifier en jeu) → Harmoniser la peau
- **Pipette : teint depuis une image …** → Harmoniser la peau
- **Inverser la coiffure** → Bibliothèque de coiffures
- **Supprimer les aperçus** → Performances et matériel
- **Importer un pack de visages (ZIP) …**
- **Coller l’image du presse-papiers (Ctrl+V)**
- **Modifier dans Blender:** Blender s’ouvre avec le visage et les cheveux. Modelez puis enregistrez avec Ctrl+S. N’ajoutez ni ne supprimez de points.
- **Modifier dans Blender:** Non repris – le visage reste inchangé : Un objet manque ou a été renommé; Les faces ou l’ordre des points ont changé. Le visage a changé entre-temps. Rouvrez-le dans Blender.
- **+1:** Même coiffure aussi chez 
- **Inutilisable comme coiffure:** Ce filtre dans Assets affiche ces visages ; cliquez sur l’un d’eux pour voir la raison.
- Certaines têtes sont construites autrement que les autres. Si le cuir chevelu ne convient pas, la coiffure n’est pas proposée ; le filtre en donne la raison.
- **Lier une bibliothèque de coiffures:** Les fichiers restent à leur place ; rien n’est copié.
- **Retirer le bandeau:** Quand le programme choisit lui-même la coiffure, il la met en miroir selon la photo et laisse de côté le bandeau.
- **Moustache seule:** En reprenant la barbe, vous pouvez aussi ne prendre que la moustache ou que la barbe du menton et des joues (seulement pour les barbes avec leurs propres pièces 3D).
- **Préréglages (fourni):** Les modèles fournis ne contiennent que des nombres, aucune coiffure. Si l’originale manque, la plus proche de vos dossiers est choisie, ou aucune si rien ne convient. La première recherche peut prendre quelques minutes.
- Les parties des yeux dans le modèle de cheveux sont omises lors de l’échange. Le visage garde ses propres yeux.
- **Avant et après côte à côte:** Dans la bibliothèque de coiffures, les flèches font défiler les coiffures.
- **Enregistrement sans perte :** À l’enregistrement d’une texture, seuls les blocs 4×4 modifiés sont recalculés ; le reste ne change pas.
- Avant d’enregistrer une texture, le programme affiche le format, la résolution, la taille du fichier et la part de surface modifiée.
- Dans le Studio de textures, les lignes UV montrent où les modèles se trouvent sur la texture et combien de triangles sont en dehors.
- Le Studio de calques mémorise les calques par visage et par texture et les réaffiche la fois suivante ; le facepack reste inchangé.
- **Affichage net:** Prend effet au prochain démarrage. Avec une mise à l’échelle Windows de 125 ou 150 %, le texte devient net ; les images paraissent proportionnellement plus petites.
- Quand plusieurs tâches tournent en même temps, le pied de page les liste une par une ; un bouton d’arrêt existe pour la création des visages.
- **Éteindre ensuite :** case à côté du bouton d’arrêt. Après la création, le PC s’éteint au bout d’un compte à rebours de 60 secondes ; « Ne pas éteindre » annule. Après un arrêt, il reste allumé. La case est décochée à chaque démarrage.
- Mode lot → **Équipe entière**
- **Plusieurs dossiers :** Après le premier dossier, « Équipe entière » demande s’il faut en ajouter un autre. Avec plusieurs dossiers, un dossier sans sous-dossiers est une équipe à part, au nom du dossier.
- **Plusieurs visages en même temps :** Lors de la création de plusieurs visages, jusqu’à 4 sont créés en parallèle si la mémoire et le processeur le permettent. Pas avec « la meilleure de 8 », en économie d’énergie ni dans les projets.
- **Dossier du club :** Un visage avec équipe (saisir ID/nom d’équipe, « Utiliser ») est créé dans `sortie\<nom>`, sinon directement dans la sortie. Les visages déjà créés ne sont pas déplacés.
- **Images de l’équipe :** Après « Équipe entière », le dossier de l’équipe contient `Screenshots` avec une image par joueur et `squad_overview.png` avec tous (nécessite le rendu du résultat).
- **Choix de la coiffure:** Les casques de protection et les bandeaux ne sont plus choisis automatiquement ; les dreadlocks et tresses seulement si rien d’autre ne convient ou si la tête du joueur en a. La fenêtre des coiffures permet toujours de choisir n’importe laquelle.
- **Yeux:** Lors de l’adaptation à la photo, les deux yeux restent à la même distance du milieu, à la même hauteur et profondeur, pour que le joueur ne louche pas dans le jeu. Recréez les visages faits auparavant.
- **Rapport qualité:** Sur « Export », « Rapport qualité » vérifie les visages sélectionnés (sinon tous) : fichiers, textures, mini-visages, écarts avec la photo, équipes et destination. Seul ce que vous cliquez est modifié.
- **Que doit-il rester dans le dossier de l’équipe ?** Au lancement de « Équipe complète », vous choisissez ce qui reste dans le dossier en plus des dossiers des joueurs et de « Screenshots ». La suppression n’a lieu qu’après une création entièrement réussie.
- Le « Rapport qualité » vérifie aussi les maillages et les yeux, entoure yeux et cheveux en 3D et corrige les yeux avec copie. Les erreurs sont rappelées avant l’export.
- Barbe d'un autre donneur (ID, vide = aucune) („Choisir la barbe en image“) Moustache · Bouc · Barbe complète: „Chercher dans tout“. „Selon la photo“. Barbe entière / Moustache seule / Menton et joues seuls.
- Correspondance avec la photo : 0–100 sur 100.
- Améliorer automatiquement (plusieurs min).
- **Aperçu de l’effectif:** Cliquez sur un visage pour ouvrir l’éditeur. Ceux à retravailler sont en premier.
- **Visages manquants:** Liste CSV avec nom ou ID, équipe et, si souhaité, note. Sans ID, le nom est cherché dans Player.bin. Un double-clic ouvre la recherche d’images.
- **Créer un pack de visages:** Le ZIP contient les fichiers du jeu, les mini-visages, une image, la liste des joueurs et un mode d’emploi en allemand et en anglais. Sans photos.
- **Reprendre les équipes**
- **Autres photos:** Deux à quatre photos de face améliorent la forme de la tête. Toutes doivent montrer le même joueur.
