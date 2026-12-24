# Référentiel des visuels App Store

Règles, latitudes et pratiques pour les images d'une fiche App Store (captures, aperçus vidéo, en-tête, résultat
de recherche, icône, évènements). Valable pour toute app iOS, pas seulement Crédit Immo ; l'application à Crédit
Immo est dans son dépôt (privé) : `docs/app-store/VISUELS.md` et, pour la chaîne de production,
`design/appstore/README.md`.

État : **brouillon du 14/12/2026**, règles maison (section 7) à valider par François. Point d'entrée : [SKILL.md](SKILL.md).

Niveau de preuve, noté sur chaque affirmation qui n'est pas une règle d'Apple :

| Marque | Sens |
|---|---|
| **[A]** | Page d'Apple lue à la source le 14/12/2026 (App Review Guidelines datées du 16/10/2026) |
| **[C]** | Constaté sur les 12 captures de l'App Store prises par François le 14/12/2026 (iPhone Duo, boutique FR) |
| **[S]** | Analyse publiée par un tiers, lue de seconde main ; **[V]** si l'auteur vend de l'outillage ASO |
| **[B]** | Constaté sur les séries de 20 apps, téléchargées le 14/12/2026 (section 6.2) |
| **[CI]** | Acquis de Crédit Immo (1.0.0 et 1.1.0) |
| **[K]** | Retours de François sur les maquettes de Kadbix, 14 au 15/12/2026 (planches : `references/directions/`) |

## 1. L'essentiel

1. 🔴 **Plus de la moitié des captures montre l'app en usage**, par appareil et par langue (règle 2.3.3). Le reste
   est libre : image de marque, texte, composition.
2. 🔴 **L'écran montré est l'app réelle** : fond, cadre, texte, recadrage et zoom sont libres, pas l'écran lui-même.
3. 🔴 **Jamais dans un visuel** : prix, URL, ©, logo d'une autre plateforme, récompense décernée par Apple,
   affirmation invérifiable, donnée d'une personne réelle, contenu au-dessus de 4+.
4. 🔴 **Une nouvelle version recopie toute la fiche de la précédente** : vérifier chaque emplacement avant de
   soumettre [CI].
5. 🟠 **Les trois premières images font le travail** : ce sont elles qui apparaissent dans la recherche, et peu de
   visiteurs font défiler la suite.
6. 🟢 **Une série par appareil**, mêmes messages, même ordre ; viser 8 images.

## 2. Les emplacements

| Visuel | Où il apparaît | Obligatoire | Nombre |
|---|---|---|---|
| Captures | Fiche (« Aperçu ») ; recherche : 1 à 3 premières selon l'orientation | 🔴 oui, au moins 1 par taille requise | 1 à 10 par taille d'appareil et par langue |
| Aperçus vidéo | Avant les captures, toujours ; lecture automatique muette, fiche et recherche | non | 0 à 3 par taille et par langue |
| Ressource d'en-tête | Bandeau en haut de la fiche (iOS 27+) | non | 1 |
| Ressource de résultat de recherche | Remplace captures, aperçus et évènements dans la recherche (iOS 27+) | non | 1 |
| Icône | Partout ; vient du build, pas de la fiche | 🔴 oui | 1 (+ variantes) |
| Évènements dans l'app | Cartes sur la fiche, dans la recherche et les onglets | non | 10 publiés à la fois |
| Pages produit personnalisées | URL propre, Apple Ads, mots-clés attribués | non | 70 par app |
| Visuels promotionnels | Mises en avant éditoriales | sur demande d'Apple | selon la demande |

Sources [A] : [screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications),
[app preview specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications),
[creative assets specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/creative-assets-specifications),
[product page](https://developer.apple.com/app-store/product-page/), [search](https://developer.apple.com/app-store/search/).

Comportements à connaître [A] :

- Sans aperçu vidéo, « the first one to three images will appear in search results », selon l'orientation. Le
  détail « 3 en portrait, 1 en paysage » n'est pas écrit par Apple ; les captures de François montrent 3 portraits
  (JCC Pokémon Live), 1 paysage (Pokémon UNITE) et 1 portrait + 1 paysage (Émulateur JOY) [C].
- Un aperçu dont le format diffère de celui des captures part dans la section « A Closer Look ».
- Une personne qui a déjà téléchargé l'app voit la carte d'évènement à la place des captures dans la recherche.
- L'en-tête et le résultat de recherche n'ont **pas** à montrer l'app en usage : Apple les dit « distinct from the
  in-use functionality requirement in app previews and screenshots ».

## 3. Spécifications

### 3.1 Captures

`.png`, `.jpg` ou `.jpeg`, **sans canal alpha ni transparence**. Portrait ou paysage pour tout iPhone et iPad.
Apple réduit la plus grande taille fournie vers les plus petites : une seule série par famille suffit.

| Appareil | Taille en portrait (px) | Statut |
|---|---|---|
| iPhone, Dynamic Island grand (6,9") | 1320 × 2868, 1290 × 2796 ou 1260 × 2736 | 🔴 série iPhone de référence |
| iPhone, Dynamic Island moyen (6,3") | 1206 × 2622 ou 1179 × 2556 | réduit depuis le grand si absent |
| iPhone Duo, écran extérieur | 1398 × 2034 | 🟠 badge « made for iPhone Duo » ; obligatoire en avril 2027 avec le SDK iOS 27.1+ |
| iPhone Duo, écran intérieur | 2007 × 2853 (2853 × 2007 en paysage) | 🟠 idem |
| iPad 13" | 2064 × 2752 ou 2048 × 2732 | 🔴 si l'app tourne sur iPad |
| Apple Watch | 422 × 514 (Ultra 3/4), 416 × 496 (Series 10 à 12), plus petites | 🔴 si app Watch ; une seule taille, identique dans toutes les langues |
| Mac | 2880 × 1800, 2560 × 1600, 1440 × 900 ou 1280 × 800 | 🔴 si app Mac |
| Apple TV, Vision Pro | 3840 × 2160 (TV : aussi 1920 × 1080) | 🔴 si app correspondante |

Les tailles plus anciennes (Face ID, bouton principal, iPad 11" et moins) sont dans la page d'Apple ; elles se
déduisent par réduction.

🟠 Deux points non tranchés par la page d'Apple : elle nomme « Dynamic Island (medium display) » comme taille
iPhone requise tout en acceptant la grande à sa place (Crédit Immo 1.1.0 est passée avec la seule 6,9") ; et elle
ne dit pas si les **deux** écrans du Duo sont exigés. Crédit Immo ne fournit que l'intérieur en paysage, et
l'emplacement Duo accepte de mélanger plié et déplié [CI].

### 3.2 Aperçus vidéo

| Point | Valeur |
|---|---|
| Durée | 15 à 30 s |
| Taille iPhone (Duo compris) | 886 × 1920 ou 1920 × 886 |
| Taille iPad | 1200 × 1600 ou 1600 × 1200 |
| Vidéo | H.264 jusqu'à High 4.0, progressif, 30 i/s au plus, 10 à 12 Mbit/s (ou ProRes 422 HQ) |
| Son | AAC stéréo 256 kbit/s, 44,1 ou 48 kHz ; lu muet par défaut |
| Fichier | `.mov`, `.m4v`, `.mp4`, 500 Mo au plus |
| Image d'affiche | 5ᵉ seconde par défaut ; non modifiable une fois approuvée |

### 3.3 En-tête et résultat de recherche (iOS 27+)

| Ressource | Format | Taille (px) | Zone sûre : largeur × hauteur à (x, y) | Fichier |
|---|---|---|---|---|
| En-tête | 21:9 | 3840 × 1646 | 1646 × 661 à (1097, 493) | `.png` |
| Résultat de recherche | 3:2 | 1920 × 1280 à 3840 × 2560 | 2168 × 1030 à (836, 765) au plus | `.png`, `.jpg` |
| Universelle (les deux) | 16:9 | 5244 × 2950 | 1402 × 962 à (1921, 660) | `.png` |

Sans alpha. Apple rogne selon l'appareil et l'orientation : seul ce qui est dans la zone sûre est garanti
visible. Variante vidéo possible (mêmes formats, 5 à 30 s, en boucle).

### 3.4 Icône

1024 × 1024, carrée, **sans coins arrondis** (le système masque), fond opaque. Fichier Icon Composer en couches
de préférence : il porte les apparences claire, sombre, transparente et teintée ; à défaut le système les
fabrique à partir d'un bitmap. Pas de capture d'écran ni de matériel Apple dans l'icône, texte seulement s'il est
essentiel. Changer l'icône de la boutique demande une nouvelle version de l'app.
Source [A] : [HIG, App icons](https://developer.apple.com/design/human-interface-guidelines/app-icons).

### 3.5 Évènements dans l'app

Carte : 16:9, de 1920 × 1080 à 3840 × 2160. Page de détail : 9:16, de 1080 × 1920 à 2160 × 3840. Image ou vidéo
(5 à 30 s, en boucle, muette).

### 3.6 Tests et variantes

- **Optimisation de la fiche** : jusqu'à 3 variantes, un test à la fois, 90 jours au plus ; porte sur l'icône, les
  captures, les aperçus, l'en-tête et le résultat de recherche.
- **Pages produit personnalisées** : 70 par app ; captures, aperçus, texte promotionnel, mots-clés et lien profond
  propres ; vérifiées sans nouvelle version de l'app.
- **Langues** : une langue sans captures reprend celles de la langue principale.

### 3.7 Apple Ads

L'annonce par défaut reprend les captures et aperçus de la fiche par défaut, « in the order they were uploaded ».
Une variante d'annonce prend ceux d'une page produit personnalisée, qui devient aussi la page d'arrivée.
Source [A] : [create ad variations](https://ads.apple.com/app-store/help/ads/0077-create-ad-variations).

## 4. Ce qu'Apple interdit ou impose

| Règle | Texte | Source |
|---|---|---|
| App en usage, à la majorité | « more than half of screenshots show the app in use », par appareil et par langue ; pas seulement « title art, login page, or splash screen » | [2.3.3](https://developer.apple.com/help/app-review/guideline-reference/2-3-3-screenshots) |
| Aperçus : capture de l'app seule | « previews may only use video screen captures of the app itself » ; ni personne filmée, ni doigts, ni cadre d'appareil | 2.3.4, [app previews](https://developer.apple.com/app-store/app-previews/) |
| Fidélité | Les visuels reflètent l'expérience réelle et suivent chaque version | 2.3 |
| Achats | Dire ce qui demande un achat, un abonnement ou un compte | 2.3.2 |
| Pas de prix | « Don't include specific pricing, discounts, website URLs, copyright symbols » | 2.3.7, [asset best practices](https://developer.apple.com/app-store/asset-best-practices/) |
| Pas de récompense Apple | « don't include any Apple-designated recognitions — such as Editor's Choice, App of the Day, Game of the Day, or Apple Design Award winner » | asset best practices |
| Rien d'invérifiable | Ni « n° 1 », ni prix non reçu | asset best practices |
| 4+ | Visuels tous publics, même pour une app classée plus haut | 2.3.8 |
| Droits et données | Droits sur tout ce qui est montré ; « fictional account information instead of data from a real person » | 2.3.9 |
| Autres plateformes | Ni nom, ni icône, ni image d'une autre plateforme, barre d'état comprise | 2.3.10 |

Texte en surimpression : autorisé (« text and image overlays »), « a short phrase that enhances your visual rather
than describes it », lisible et traduit. Ne pas consacrer une capture entière aux distinctions ou à un appel à
l'action.

🟠 **Appareils dessinés.** Les [marketing guidelines](https://developer.apple.com/app-store/marketing/guidelines/)
demandent les cadres fournis par Apple, « as is », sans inclinaison, sans rendu 3D, dernière génération. Elles
visent la communication hors boutique ; aucune page lue ne dit qu'elles lient les captures. Des fiches en ligne
inclinent leurs appareils (Visuary [C], Structured [S]). Position maison : cadre droit ou pas de cadre.

## 5. Les latitudes

Ce que la règle de majorité et la liberté de composition permettent, avec ce qu'on a vu.

| Latitude | Appui | Vu chez |
|---|---|---|
| **Image de marque en tête**, sans interface | Minorité des captures libre (2.3.3) | Claude : portrait photo et « L'IA de résolution des problèmes » [C] ; Revolut, (Not Boring) Camera, CapWords [B] |
| **Composition continue** sur 2 ou 3 captures | « An image may span several screenshots » (2.3.3) [A] | Visuary [C] ; CapWords, Structured, Tide Guide, Revolut, 7 séries sur 20 [B] |
| **Zoom ou détail agrandi** d'un écran | Recadrage libre tant que l'écran est réel | Claude : notifications agrandies sur photo [C] ; Flighty, (Not Boring) Camera, Tiimo, 8 séries sur 20 [B] |
| **Sans cadre d'appareil** | Rien n'impose un cadre | Claude [C] ; Revolut, Duolingo [B] |
| **Élément qui sort du cadre** | Surimpression d'image autorisée | Muse : la mascotte chevauche l'interface [C] |
| **Portrait et paysage mélangés** dans une série | Les deux orientations sont acceptées par taille | Strava et Muse sur Duo : plié en portrait puis déplié en paysage [C] |
| **Capture nue**, sans texte ni fond | Rien n'impose une légende | JCC Pokémon Live [C] ; aucune des 20 séries regardées [B] |
| **Capture pédagogique** (expliquer, pas lister) | Libre | Flighty : « #1 cause of delays » [B] |
| **Capture « confidentialité »** | Libre | Gentler Streak, Copilot Money, (Not Boring) Camera [B] |
| **Preuve en dernière image** (presse, avis) | Citations vérifiables, hors distinctions Apple | Play, Structured, CapWords [B] |
| **Opération du moment en 1re image** | Libre ; à retirer une fois passée | Flighty : « 2026 Flighty Passport » [B] |
| **Mentions légales en pied d'image** | Libre ; utile en finance | Revolut, sur chaque image [B] |
| **Fond photo** | Droits à détenir (2.3.9) | Claude, en-têtes Strava et Pokémon GO [C] |
| **En-tête de pure marque** | Pas d'exigence d'app en usage | Strava (photo et logo), Pokémon GO (logo et personnage) [C] |

## 6. Ce que font les fiches observées

### 6.1 Les 12 captures de François [C]

| Fiche | Ce qu'on voit | À retenir |
|---|---|---|
| Claude | Série paysage pour le Duo (fond photo, interface agrandie, sans cadre) ; série iPhone en portrait avec image de marque en tête ; légende à empattements en haut | 🟢 une identité tenue sur toutes les séries ; 🟠 série Duo en anglais, série iPhone en français |
| Strava | En-tête photo et logo ; Duo plié en portrait puis déplié en paysage, légende en haut, fond dégradé sombre | 🟢 montre les deux états du Duo ; 🟠 légendes en anglais sur la boutique française |
| LinkedIn | Aperçu vidéo illustré en tête, puis portraits classiques : légende en haut, appareil cadré, fond uni | 🟠 vidéo en anglais ; cadres d'iPhone anciens repris sur Duo, pas de série Duo |
| Muse de Meta | Première capture large (Duo déplié), légende au-dessus, dégradé bleu, mascotte en surimpression | 🟢 la capture large occupe toute la largeur de la fiche |
| Visuary | 3 portraits dans la recherche : légende en haut, mention « iPhone Pro / Pro Max requis », appareils inclinés, composition continue | 🟢 prérequis annoncé dès la 1re image ; 🟠 appareils inclinés |
| Pokémon GO | En-tête 21:9 (logo, personnage, photo), cartes d'évènements | 🟢 l'en-tête porte la marque, les évènements l'actualité |
| Émulateur JOY | Recherche : un portrait et un paysage côte à côte, Duo dessiné | 🟢 usage de la place offerte par le Duo |
| Pokémon UNITE, JCC Live, Masters EX | Captures de jeu brutes ; Masters EX avec bandes noires | 🔴 bandes noires : série non refaite pour l'appareil |
| Design Home | Captures où le texte occupe presque tout | 🟠 à la limite de la règle de majorité |

### 6.2 Lauréats et apps les plus téléchargées

Séries iPhone de 20 apps regardées le 14/12/2026 par l'API iTunes (boutique française, sauf Copilot Money :
boutique américaine), marquées **[B]**. L'API sert des vignettes : les tailles en pixels n'ont pas été contrôlées.

Listes de référence [A] : [Apple Design Awards 2026](https://developer.apple.com/design/awards/),
[2025](https://developer.apple.com/design/awards/2025/), [2024](https://developer.apple.com/design/awards/2024/),
[App Store Awards 2026](https://developer.apple.com/app-store/app-store-awards-2026/). Apps gratuites les plus
téléchargées en France en 2026 [S] : ChatGPT, Google Gemini, Claude, Shop, WhatsApp, France Identité, TikTok,
Revolut, CapCut, Google ([iPhonesoft](https://iphonesoft.fr/2026/12/09/apple-apps-jeux-plus-telecharges-2026-france)).

| App (titre) | Nb | 1re image | Fond et appareil | Particularités |
|---|---|---|---|---|
| Claude (top 3 FR) | 10 | Marque : portrait photo, sans interface | Photos sombres, cartes d'interface sans cadre | Légende à empattements ; main tenant le téléphone ; traduit |
| ChatGPT (n° 1) | 8 | Fonction | Dégradé pastel, cadre fin | Gabarit strictement uniforme, 2 à 4 mots ; traduit |
| Google Gemini (n° 2) | 8 | Fonction | Blanc, cadre noir | Mot-clé en couleur dans chaque légende ; traduit |
| Revolut (top 10 FR) | 9 | Marque : carte bancaire, « 85 millions de clients », prix de la presse | Noir, interface sans cadre | **Mentions légales en pied de chaque image** ; cartes à cheval sur deux images ; traduit |
| Duolingo | 8 | Fonction | Une couleur vive par image, sans cadre | Légende en minuscules ; mascotte débordant ; traduit |
| Strava (App Watch de l'année 2025) | 10 | Laurier Apple + logo | Orange uni, cadre droit | 🔴 « Gewinner » (allemand) et écrans en espagnol sur la boutique française |
| Flighty (ADA 2023) | 10 | Opération du moment (« 2026 Flighty Passport ») | Violet sombre, cadres droits, inclinés ou rognés | Citation du New York Times ; 2 images pédagogiques ; dernière image : grille « et bien plus » ; non traduit |
| Things 3 (App Mac de l'année 2026) | 8 | Fonction | Bleu uni, cadre droit | Légende en phrase avec début en gras ; une image en mode sombre ; traduit |
| Tiimo (App iPhone de l'année 2025) | 8 | Promesse + 4 lauriers Apple | Lilas, cadre droit | Légendes en haut ou en bas ; main ; citation d'utilisateur ; traduit |
| Structured (finaliste ADA 2026) | 8 | Lauriers Apple + Forbes, téléphone incliné à cheval sur 2 images | Rose uni | Dernière image : presse et avis ; traduit |
| Gentler Streak (ADA 2024) | 10 | Promesse + main | Blanc, accents orange | Image 2 : « App de l'année & Apple Design Awards, lauréate » ; image « Confidentialité à 100 % » ; traduit |
| Crouton (ADA 2024) | 5 | Promesse + laurier ADA | Une couleur par image, cadre ancien | Non traduit |
| Bears Gratitude (ADA 2024) | 5 | Fonction | Une couleur pastel par image | Aucun laurier ; dernière image : « iPhone, iPad, Mac » ; non traduit |
| CapWords (ADA 2025) | 9 | Marque : collage + 2 lauriers Apple | Une couleur par image | Téléphone à cheval sur 1 et 2, cartes sur 6 à 8 ; dernière image : avis ; traduit |
| Copilot Money (finaliste ADA 2024) | 10 | Promesse + lauriers Apple | Bleu clair, cadre droit | Surtitre de rubrique sur chaque image ; dernière : « Private by design » |
| Tide Guide (ADA 2026) | 7 | Promesse + lauriers Apple | Bleu, cadre droit | Montre à cheval sur deux images ; coquille « Live Activites » ; non traduit |
| Moonlitt (ADA 2026) | 10 | Promesse + laurier ADA | Bleu nuit uni, cadre droit | Lauriers et citations sur 5 images ; traduit |
| (Not Boring) Camera (App iPhone de l'année 2026) | 8 | Marque : objet 3D, laurier ADA, « 15 000+ avis » | Noir, gros plans sur l'interface | Légendes en haut ou en bas ; dernière : « 100% Private » ; non traduit |
| Halide | 5 | Promesse | Photo floutée, cadre ancien | Série manifestement ancienne ; traduit |
| Play (ADA 2025) | 10 | Promesse + distinctions MacStories | Rose, cadre droit | Avant-dernière : citations de presse ; traduit |

Constats sur ces 20 séries [B] :

| Constat | Mesure |
|---|---|
| Portrait sur iPhone | 20 sur 20 (iPad en paysage chez Flighty, Crouton, Bears, CapWords, Copilot, Halide) |
| Nombre de captures | De 5 à 10, médiane 8 ; 7 séries utilisent les 10 |
| Légende sur chaque image, en haut | 16 sur 20 ; les autres alternent haut et bas |
| Une distinction Apple en 1re ou 2e image | 11 sur 20 : presque tous les lauréats |
| Preuve sociale autre (presse, avis, nombre d'utilisateurs) | 8 sur 20, souvent en dernière image |
| Élément à cheval sur deux images | 7 sur 20, surtout des lauréats |
| Gros plan ou appareil rogné sur une partie de l'écran | 8 sur 20 |
| Appareil incliné | 4 sur 20 (Flighty, Structured, CapWords, Moonlitt) |
| Image dédiée à la confidentialité | 3 sur 20 (Gentler Streak, Copilot, (Not Boring) Camera) |
| Traduit en français | 14 sur 19 (boutique française) |

Deux familles :

- **Géants** (ChatGPT, Gemini, Duolingo, Revolut, Claude) : gabarit uniforme, légendes de 2 à 5 mots, tout
  traduit, aucune distinction Apple. Claude et Revolut ouvrent sur une image de marque sans interface.
- **Lauréats et indépendants** : distinction en tête, composition qui varie, éléments à cheval, gros plans, image
  de preuve ou de confidentialité en fin de série, traduction souvent absente.

🟠 **Écart règle / pratique.** Apple écrit de ne pas montrer ses distinctions ; 11 séries sur 20 le font, dont
celles de ses propres lauréats, et elles sont en ligne. La règle n'est donc pas appliquée à la vérification.

Données publiées [S] [V], en complément :

| Constat | Mesure | Source |
|---|---|---|
| Portrait en tête | 97,8 % de 1 499 apps | [SnapMonk 2026](https://snapmonk.com/blog/state-of-app-store-screenshots-2026) [V] |
| Nombre de captures | Médiane 7 ; 9 % utilisent les 10 | SnapMonk [V] |
| Légendes peu lisibles | 62 % échouent au contraste (992 apps) | [A. Singh 2026](https://dev.to/aloksinghdev/state-of-app-store-screenshots-2026-992-top-free-iphone-apps-8-open-checks-2837) [S] |
| Pas de captures iPad | 71 % des apps iPhone du haut des classements | SnapMonk [V] |
| Défilement | 11 à 15 % atteignent la 5e image | [SplitMetrics, vers 2018](https://splitmetrics.com/blog/apple-screenshots-scroll-depth/) [V], pages de test |
| Aperçu vidéo | Simply Piano : la fiche **sans** aperçu gagne de 3 % | [Apple](https://developer.apple.com/app-store/product-page-optimization/) [A] |

Sans preuve publiée : l'effet d'une composition continue, du cadre d'appareil, de la position ou de la longueur
d'une légende.

## 7. Règles maison

| Sujet | Règle | Raison |
|---|---|---|
| Rôle des 3 premières | 1 : la promesse (image de marque ou écran phare) ; 2 et 3 : les deux usages principaux | Seules visibles dans la recherche |
| Nombre | 8 par appareil | Médiane de 8 sur 20 séries, de 7 sur le marché ; peu de défilement |
| Majorité | Au plus 3 images sans app en usage sur 8, compte fait par appareil et par langue | 2.3.3 |
| Légende | En haut, 2 à 7 mots, un bénéfice, traduite | Usage quasi général ; conseil d'Apple |
| Lisibilité | Lisible à la taille d'une vignette de recherche ; contraste d'au moins 4,5:1 | 62 % des apps échouent |
| Sombre et clair | Au moins une capture en mode sombre si l'app le propose | Conseil d'Apple |
| Séries | Mêmes messages et même ordre sur chaque appareil ; iPad et Duo refaits, jamais étirés | Bandes noires de Masters EX |
| Duo | Série dédiée ; montrer l'écran déplié, en paysage si la mise en page y gagne | Badge, obligatoire en avril 2027 |
| Appareil | Sans cadre, ou cadre droit ; jamais incliné | Marketing guidelines |
| Données | Jeu de démo fictif, barre d'état à 9:41 | 2.3.9 |
| Écran | Capture réelle du simulateur, jamais d'écran recréé | 2.3.3 ; maquettes retirées [CI] |
| Preuve sociale | Presse, avis ou nombre d'utilisateurs vérifiables, plutôt en dernière image. Distinction Apple : 🟠 à trancher (proscrite par écrit, affichée par 11 séries sur 20) | Asset best practices ; section 6.2 |
| Finance | Mention « simulation indicative » en pied d'image si un chiffre peut être pris pour une offre | Pratique de Revolut |
| Relecture | Chaque langue relue image par image, écran compris | « Gewinner » chez Strava, coquille chez Tide Guide |
| Aperçu vidéo | Seulement s'il montre ce qu'une image ne montre pas ; à tester avant de généraliser | Résultat contraire publié par Apple |
| En-tête, recherche | Marque et promesse dans la zone sûre, décor hors zone | Rognage par Apple |
| Charte | Une seule, de l'icône aux captures | Conseil d'Apple |
| En-tête et recherche : composition | Un élément de marque géant qui sort du cadre, un fond texturé, **un** appareil net (pas deux estompés), le bloc de marque dans la zone sûre | Version « petit logo et deux téléphones estompés » jugée « pas assez travaillée, pas assez impactante » [K] |
| Résultat de recherche : lisibilité | Un titre lisible en vignette et le gros plan du chiffre qui vend l'écran, plutôt qu'un téléphone entier illisible | Idem [K] |
| En-tête et recherche : couleur | La couleur de la marque, même au-dessus d'une série sombre | Variante jaune préférée à la variante nuit pour les deux [K] |
| Capture hors gabarit | Une capture en grande taille de texte ne se met pas dans un cadre d'appareil : la montrer en gros plans, ou la refaire | Image « mot de passe + fichier clé » jugée « ratée » [K] |
| Contenu des captures | Relire chaque capture pour un nom de tiers ou une URL visible, pas seulement les légendes | « KeePass » et « eff.org » visibles dans les maquettes de Kadbix, relevés en revue [K] |
| Choix d'une direction | Proposer trois directions rendues en planches avant de produire ; l'opérateur en retient une | Kadbix : trois directions, « nuit » retenue [K] |

## 8. Production

Dans ce skill : les tailles sous forme vérifiable (`gfx/sizes.json`), la mise en page en données
(`gfx/`, format dans `gfx/FORMAT.md`), la méthode de capture (`capture.md`), les planches d'autres fiches
(`scripts/benchmark.py`) et les références graphiques (`references/`).

Chaîne éprouvée sur Crédit Immo [CI], à reprendre telle quelle :

1. **Mode démo** dans l'app, compilé en Debug seulement : données fictives en mémoire, écran et défilement choisis
   par argument de lancement.
2. **Captures brutes** du simulateur par script, une par écran et par appareil.
3. **Mise en page** décrite en données (`contenu.json` : accroche, sous-titre, palette, écran), rendue en HTML à la
   taille exacte puis photographiée (Playwright) ; le rendu s'arrête si un texte sort de la zone sûre.
4. **Aperçus** filmés sur simulateur à vitesse réelle, encodés et contrôlés par script (taille, durée, débit).
5. **Assemblage** d'une fiche locale complète, **envoi** par l'API (bibliothèque d'assets), puis **vérification**
   de chaque emplacement.
6. **Archive** de la série publiée, hors git : zip et empreinte joints à la release de la version.

Leçons [CI] :

- La 1.1.0 est partie avec les aperçus et l'en-tête de la 1.0.0, recopiés par App Store Connect (#342) : la
  vérification complète est obligatoire avant chaque soumission.
- Les captures `simctl` portent un canal alpha : les PNG finaux doivent être réécrits sans.
- Pas d'interpolation d'images dans les aperçus : elle fabrique des images que l'app n'a jamais affichées.
- Le dépliage du Duo ne se scripte pas : à la main, ou par Claude dans le volet Simulateur de Claude Code Desktop
  (`../app-publish/references/claude-simulator.md`) ; taille contrôlée par le script.
- Les visuels ne sont pas versionnés dans git (binaires lourds).

## 9. Avant de soumettre

- [ ] Chaque taille requise a sa série ; aucune image étirée ni bandes noires
- [ ] Plus de la moitié des captures montre l'app en usage, par appareil et par langue
- [ ] Ni prix, ni URL, ni ©, ni autre plateforme, ni distinction Apple, ni affirmation invérifiable
- [ ] Données fictives, contenu 4+, droits détenus sur photos et polices
- [ ] PNG sans alpha, tailles exactes
- [ ] Les 3 premières images se lisent à la taille d'une vignette
- [ ] Légendes traduites dans chaque langue de la fiche
- [ ] En-tête et résultat de recherche : texte et sujet dans la zone sûre
- [ ] Aperçus : 15 à 30 s, capture de l'app seule, image d'affiche choisie
- [ ] Tous les emplacements vérifiés contre la fiche locale, emplacements hérités compris
- [ ] Série archivée avec la version

## 10. Non vérifié

| Point | Pourquoi | Pour lever le doute |
|---|---|---|
| Tailles en pixels, aperçus vidéo, en-têtes et séries Duo des 20 apps | L'API iTunes ne sert que des vignettes de captures | Constat sur appareil |
| Specs des visuels promotionnels demandés par l'éditorial | Page `help.apple.com/asc/appspromoart` rendue en JavaScript, non lue | Lecture dans un navigateur, le jour où Apple en demande |
| Espace colorimétrique et résolution des captures | Absent de la page d'Apple | Essai d'envoi |
| Les deux écrans du Duo sont-ils exigés | Non précisé par Apple | Essai dans App Store Connect avant avril 2027 |
| Ce que voit dans la recherche quelqu'un qui a déjà l'app, sans évènement | Non documenté | Constat sur appareil |
| Nombre de captures par page personnalisée ou variante de test | Non écrit ; sans doute 10 et 3 | Lecture dans App Store Connect |
