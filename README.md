# 📦 Olist — Tableau de bord e-commerce

Application **Streamlit** d'analyse du dataset
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(environ 100 000 commandes passées au Brésil entre 2016 et 2018).

**🔗 App en ligne : https://olist-dashboard-t5uw9stjtpcwgsmmnnr9es.streamlit.app**

Construite à partir du modèle [streamlit_da](https://github.com/Zen1400/streamlit_da).

## Questions étudiées

| Onglet | Question |
|---|---|
| 📈 Ventes | Comment évoluent le chiffre d'affaires et le nombre de commandes ? Quels jours et heures sont les plus actifs ? |
| 🛍️ Produits | Quelles catégories rapportent le plus ? Lesquelles sont les moins bien notées ? |
| 🗺️ Géographie | Quels États achètent le plus ? Où la livraison est-elle la plus lente ? |
| 🚚 Livraison & satisfaction | Les retards de livraison font-ils baisser la note des clients ? |
| 💳 Paiements | Quels moyens de paiement sont utilisés, et en combien de mensualités ? |
| 📄 Données | Tableau des commandes filtrées, téléchargeable en CSV |

Les filtres de la barre latérale (période, États, catégories, commandes livrées) s'appliquent à tous les onglets.
En haut : chiffre d'affaires, nombre de commandes, panier moyen, note moyenne et taux de retard.

## Installation

1. Télécharger le dataset sur Kaggle et placer ces CSV dans le dossier `data/` :
   - `olist_orders_dataset.csv`
   - `olist_order_items_dataset.csv`
   - `olist_order_payments_dataset.csv`
   - `olist_order_reviews_dataset.csv`
   - `olist_customers_dataset.csv`
   - `olist_products_dataset.csv`
   - `olist_sellers_dataset.csv`
   - `product_category_name_translation.csv`

   (`olist_geolocation_dataset.csv` n'est pas utilisé.)

2. Installer et lancer :

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Déploiement (Streamlit Community Cloud)

1. Mettre ce dossier sur GitHub, **CSV du dossier `data/` compris**.
2. Sur [share.streamlit.io](https://share.streamlit.io) : *Create app* → choisir le dépôt → fichier principal `app.py`.

## Définitions

- **Montant d'une commande** = somme des prix des articles + frais de port.
- **Délai de livraison** = date de livraison − date d'achat (en jours).
- **En retard** = livrée après la date estimée annoncée au client.
- **Note** = moyenne des avis (1 à 5) laissés sur la commande.
