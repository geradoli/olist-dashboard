# Analyse Streamlit — Tableau de bord Olist

Description détaillée du fichier `app.py` : ce que fait l'application et comment elle est construite.

## Vue d'ensemble

`app.py` est une application **Streamlit** d'une seule page (mise en page large) qui analyse environ **100 000 commandes** passées sur la place de marché brésilienne **Olist** entre 2016 et 2018.

- **pandas** sert à charger et préparer les données ;
- **Plotly Express** sert à tracer des graphiques interactifs (survol, zoom).

Le code est organisé en 4 étapes :

1. Chargement et préparation des données
2. Filtres (barre latérale)
3. En-tête et indicateurs clés
4. Six onglets d'analyse

Lancement : `streamlit run app.py`

---

## 1. Chargement et préparation des données

### Lecture des fichiers

La fonction `lire()` lit un CSV du dossier `data/`. Le chemin est calculé à partir de l'emplacement de `app.py` (`Path(__file__).parent / "data"`), donc l'application fonctionne quel que soit le dossier d'où on la lance.

### Mise en cache

La fonction `charger_donnees()` est décorée par `@st.cache_data`. Les 8 CSV (environ 62 Mo) ne sont lus et fusionnés **qu'une seule fois** : à chaque interaction avec un filtre, Streamlit réutilise le résultat gardé en mémoire au lieu de tout recharger.

### Préparation des données

**Catégories de produits**
- Traduction des noms de catégories du portugais vers l'anglais grâce au fichier `product_category_name_translation.csv`.
- Si la traduction manque, on garde le nom portugais ; s'il n'y a pas de catégorie, on met « inconnue ».
- Les `_` sont remplacés par des espaces pour la lisibilité.

**Table `commandes` (une ligne par commande)**, construite par jointures successives :
- l'**État du client** et son identifiant unique (fichier `customers`) ;
- le **montant** : somme des prix des articles + somme des frais de port, ainsi que le **nombre d'articles** (agrégation de `items` par commande) ;
- la **note** : moyenne des avis, car une commande peut avoir plusieurs avis ;
- trois indicateurs calculés :
  - **délai de livraison** = date de livraison − date d'achat (en jours),
  - **retard** = date de livraison − date de livraison estimée (en jours),
  - **`en_retard`** = vrai si le retard est supérieur à 0 ;
- une colonne **`mois`** (date ramenée au 1er du mois), utilisée pour les courbes mensuelles.

**Table `articles` (une ligne par article vendu)**
- Chaque article reçoit sa catégorie, l'État du vendeur et les informations de sa commande (date, statut, État du client, note).
- C'est la table utilisée pour les analyses par catégorie.

**Table `paiements`** : conservée telle quelle.

### Contrôle des fichiers

Avant le chargement, l'application vérifie que les 8 CSV nécessaires sont présents. S'il en manque, elle affiche la liste des fichiers absents, indique où télécharger le dataset (Kaggle), puis s'arrête proprement avec `st.stop()` au lieu de planter.

Fichiers utilisés :

| Fichier | Contenu |
|---|---|
| `olist_orders_dataset.csv` | Commandes (dates, statut) |
| `olist_order_items_dataset.csv` | Articles de chaque commande (prix, frais de port) |
| `olist_order_payments_dataset.csv` | Paiements (type, mensualités, montant) |
| `olist_order_reviews_dataset.csv` | Avis clients (notes de 1 à 5) |
| `olist_customers_dataset.csv` | Clients (État) |
| `olist_products_dataset.csv` | Produits (catégorie) |
| `olist_sellers_dataset.csv` | Vendeurs (État) |
| `product_category_name_translation.csv` | Traduction des catégories |

---

## 2. Filtres (barre latérale)

Quatre filtres s'appliquent à **tous les onglets** :

| Filtre | Fonctionnement |
|---|---|
| **Période d'achat** | Sélecteur de deux dates, bornées par la première et la dernière commande. Tant que les deux dates ne sont pas choisies, l'application affiche un message et attend. |
| **États (clients)** | Choix multiple. Vide = tous les États. |
| **Catégories de produits** | Choix multiple. On garde les commandes contenant au moins un article de ces catégories. |
| **Seulement les commandes livrées** | Coché par défaut. Exclut les commandes annulées, en cours, etc. |

**Fonctionnement technique**
- Le code construit un **masque booléen** et ajoute une condition pour chaque filtre actif (`&=`).
- Il en déduit trois sous-ensembles cohérents entre eux :
  - `cmd` : les commandes retenues ;
  - `art` : leurs articles (restreints aussi aux catégories choisies) ;
  - `pay` : leurs paiements.
- Le nombre de commandes sélectionnées s'affiche sous les filtres.
- Si aucune commande ne correspond, un avertissement s'affiche et l'application s'arrête.

---

## 3. En-tête et indicateurs clés

Deux fonctions utilitaires :
- `fmt()` : formate les nombres avec une espace comme séparateur de milliers (ex. « 15 843 553 ») ;
- `a_retenir()` : affiche un encadré bleu de conclusions sous chaque analyse.

Sous le titre, **5 indicateurs clés (KPI)** calculés sur les données filtrées :

1. **Chiffre d'affaires** : somme des montants (produits + frais de port), en réais (R$) ;
2. **Nombre de commandes** ;
3. **Panier moyen** : montant moyen par commande ;
4. **Note moyenne** sur 5 ;
5. **Livraisons en retard** : pourcentage de commandes livrées après la date estimée.

Le reste du contenu est réparti dans 6 onglets.

---

## 4. Onglets d'analyse

### 📈 Ventes

**Graphiques**
- **Courbe mensuelle**, avec un bouton pour basculer entre chiffre d'affaires et nombre de commandes.
- **Histogramme par jour de la semaine** (ordre lundi → dimanche).
- **Histogramme par heure de la journée** (24 barres).

**À retenir**
- Forte croissance : le chiffre d'affaires passe d'environ R$ 6,9 M en 2017 à R$ 8,5 M sur les 8 premiers mois de 2018.
- Pic en novembre 2017 (7 289 commandes, R$ 1,15 M) : effet du Black Friday. Les ventes se stabilisent ensuite autour de 6 000 à 7 000 commandes par mois en 2018.
- On achète surtout en semaine (le lundi est le jour le plus actif, 16 % des commandes) et en journée : 81 % des commandes entre 10 h et 22 h, avec un pic vers 16 h.
- ➡️ Les campagnes marketing ont intérêt à cibler les débuts de semaine et les grands événements commerciaux.

### 🛍️ Produits

**Graphiques**
- Un **curseur** pour choisir le nombre de catégories affichées (de 5 à 30, 10 par défaut).
- Deux **barres horizontales** côte à côte : top des catégories par chiffre d'affaires et top par nombre d'articles vendus. La comparaison montre qu'une catégorie très vendue n'est pas forcément la plus rentable.
- Un **tableau des catégories les moins bien notées**, limité aux catégories d'au moins 50 articles vendus (pour éviter des notes peu fiables calculées sur trop peu de ventes).

**À retenir**
- Santé & beauté est la catégorie qui rapporte le plus (R$ 1,23 M), devant montres & cadeaux (R$ 1,17 M) et linge de maison (*bed bath table*, R$ 1,02 M).
- Linge de maison est la catégorie la plus vendue en volume (près de 11 000 articles) mais pas la plus rentable, car ses produits sont moins chers. À l'inverse, montres & cadeaux vend moins mais plus cher.
- Les ventes sont concentrées : 10 catégories sur 74 font 62 % du chiffre d'affaires.
- Les meubles de bureau (*office furniture*) sont les moins bien notés (3,51 / 5), sans doute à cause de produits lourds, plus difficiles à livrer et à monter.

### 🗺️ Géographie

**Graphiques**
- **Commandes par État du client** (barres triées).
- **Délai moyen de livraison par État**, trié du plus rapide au plus lent.

**À retenir**
- São Paulo (SP) représente à lui seul 42 % des commandes. Avec Rio (RJ, 13 %) et le Minas Gerais (MG, 12 %), le Sud-Est fait plus des deux tiers des ventes.
- Le délai de livraison dépend fortement de la distance : 8 jours en moyenne à São Paulo, contre 26 à 29 jours dans les États du Nord (Amazonas, Amapá, Roraima).
- Rio de Janeiro est un cas particulier : délai élevé (15 jours) pour un grand marché, et note moyenne inférieure à la moyenne nationale (3,97 contre 4,16 / 5).
- ➡️ Ouvrir des entrepôts ou recruter des vendeurs hors de São Paulo raccourcirait les délais.

### 🚚 Livraison & satisfaction

Cet onglet répond à la question centrale du projet : **les retards de livraison font-ils baisser la note des clients ?**

**Graphiques**
- **Note moyenne « à l'heure » vs « en retard »** (barres, échelle de 0 à 5).
- **Note moyenne par tranche de délai** : ≤ 7 j, 8-14 j, 15-21 j, 22-30 j, > 30 j (découpage avec `pd.cut`).
- **Répartition des notes** de 1 à 5.

**À retenir**
- Oui, les retards font nettement baisser la note : 4,29 / 5 pour une commande livrée à l'heure, contre 2,27 / 5 pour une commande en retard.
- Plus la livraison est longue, plus la note baisse : 4,41 / 5 pour une livraison en 7 jours ou moins, 3,49 entre 22 et 30 jours, et 2,18 au-delà de 30 jours.
- Seulement 6,7 % des commandes arrivent en retard : Olist annonce des dates prudentes, et les colis arrivent en moyenne environ 12 jours avant la date estimée (délai réel moyen : 12 jours).
- Les clients sont globalement satisfaits : 59 % de notes à 5 étoiles, mais près de 10 % de notes à 1 étoile.
- ➡️ La logistique est le principal levier pour améliorer la satisfaction client.

### 💳 Paiements

**Graphiques**
- **Graphique en anneau** : part de chaque moyen de paiement.
- **Histogramme du nombre de mensualités** pour les paiements par carte de crédit.

**À retenir**
- La carte de crédit domine (74 % des paiements), suivie du boleto (19 %), un bon de paiement brésilien réglé en espèces ou en ligne.
- Les deux tiers des paiements par carte sont étalés sur plusieurs mensualités (3 en médiane) : le paiement en plusieurs fois est une habitude très répandue au Brésil.
- ➡️ Proposer le paiement fractionné est indispensable pour vendre sur ce marché.

### 📄 Données

- **Tableau interactif** des commandes filtrées, avec 9 colonnes : identifiant, date d'achat, statut, État du client, nombre d'articles, montant total, note, délai de livraison, retard.
- **Bouton de téléchargement** des données filtrées en CSV (`olist_commandes_filtrees.csv`).

---

## Définitions

- **Montant d'une commande** = somme des prix des articles + frais de port.
- **Délai de livraison** = date de livraison − date d'achat (en jours).
- **En retard** = livrée après la date de livraison estimée annoncée au client.
- **Note** = moyenne des avis (de 1 à 5) laissés sur la commande.

## Points à connaître

- **Les encadrés « À retenir » sont écrits en dur** : leurs chiffres ont été calculés une fois sur l'ensemble des commandes livrées et **ne changent pas avec les filtres** (c'est indiqué dans l'encadré). Les indicateurs clés et les graphiques, eux, suivent les filtres.
- **Le fichier `olist_geolocation_dataset.csv` n'est pas utilisé** (il est dans le `.gitignore`) : la géographie est présentée par État sous forme de barres, sans carte.
