"""
Tableau de bord Olist — analyse du e-commerce brésilien (2016-2018)
Données : https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
Lancer : streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(page_title="Olist — Tableau de bord", page_icon="📦", layout="wide")


# ---------------------------------------------------------------------------
# 1. Chargement et préparation des données
# ---------------------------------------------------------------------------
def lire(nom: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / nom, **kwargs)


@st.cache_data(show_spinner="Chargement des données…")
def charger_donnees():
    orders = lire(
        "olist_orders_dataset.csv",
        parse_dates=[
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    )
    items = lire("olist_order_items_dataset.csv")
    payments = lire("olist_order_payments_dataset.csv")
    reviews = lire("olist_order_reviews_dataset.csv")
    customers = lire("olist_customers_dataset.csv")
    products = lire("olist_products_dataset.csv")
    sellers = lire("olist_sellers_dataset.csv")
    traduction = lire("product_category_name_translation.csv")

    # Catégories en anglais (plus lisibles que le portugais)
    products = products.merge(traduction, on="product_category_name", how="left")
    products["categorie"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("inconnue")
        .str.replace("_", " ")
    )

    # --- Table "commandes" : une ligne par commande ---
    cmd = orders.merge(customers[["customer_id", "customer_unique_id", "customer_state"]],
                       on="customer_id", how="left")

    montant = items.groupby("order_id").agg(
        prix_produits=("price", "sum"),
        frais_port=("freight_value", "sum"),
        nb_articles=("order_item_id", "count"),
    )
    cmd = cmd.merge(montant, on="order_id", how="left")
    cmd["montant_total"] = cmd["prix_produits"] + cmd["frais_port"]

    # Une commande peut avoir plusieurs avis : on garde la note moyenne
    notes = reviews.groupby("order_id")["review_score"].mean().rename("note")
    cmd = cmd.merge(notes, on="order_id", how="left")

    # Délais de livraison
    cmd["delai_livraison_j"] = (
        cmd["order_delivered_customer_date"] - cmd["order_purchase_timestamp"]
    ).dt.days
    cmd["retard_j"] = (
        cmd["order_delivered_customer_date"] - cmd["order_estimated_delivery_date"]
    ).dt.days
    cmd["en_retard"] = cmd["retard_j"] > 0
    cmd["mois"] = cmd["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    # --- Table "articles" : une ligne par article vendu ---
    art = items.merge(products[["product_id", "categorie"]], on="product_id", how="left")
    art = art.merge(sellers[["seller_id", "seller_state"]], on="seller_id", how="left")
    art = art.merge(cmd[["order_id", "order_purchase_timestamp", "order_status",
                         "customer_state", "note"]], on="order_id", how="left")

    return cmd, art, payments


fichiers_requis = [
    "olist_orders_dataset.csv", "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv", "olist_products_dataset.csv",
    "olist_sellers_dataset.csv", "product_category_name_translation.csv",
]
manquants = [f for f in fichiers_requis if not (DATA_DIR / f).exists()]
if manquants:
    st.error(
        "Fichiers manquants dans le dossier `data/` :\n\n"
        + "\n".join(f"- `{f}`" for f in manquants)
        + "\n\nTélécharge le dataset sur Kaggle (Brazilian E-Commerce Public Dataset by Olist) "
        "et place les CSV dans `data/`."
    )
    st.stop()

commandes, articles, paiements = charger_donnees()


# ---------------------------------------------------------------------------
# 2. Filtres (barre latérale)
# ---------------------------------------------------------------------------
st.sidebar.header("🔎 Filtres")

date_min = commandes["order_purchase_timestamp"].min().date()
date_max = commandes["order_purchase_timestamp"].max().date()
periode = st.sidebar.date_input("Période d'achat", (date_min, date_max),
                                min_value=date_min, max_value=date_max)
if not isinstance(periode, (tuple, list)) or len(periode) != 2:
    st.sidebar.info("Choisis une date de début et une date de fin.")
    st.stop()
debut, fin = pd.Timestamp(periode[0]), pd.Timestamp(periode[1]) + pd.Timedelta(days=1)

etats = sorted(commandes["customer_state"].dropna().unique())
etats_choisis = st.sidebar.multiselect("États (clients)", etats, placeholder="Tous")

categories = sorted(articles["categorie"].dropna().unique())
cats_choisies = st.sidebar.multiselect("Catégories de produits", categories, placeholder="Toutes")

seulement_livrees = st.sidebar.checkbox("Seulement les commandes livrées", value=True)

# Application des filtres
masque = commandes["order_purchase_timestamp"].between(debut, fin, inclusive="left")
if etats_choisis:
    masque &= commandes["customer_state"].isin(etats_choisis)
if seulement_livrees:
    masque &= commandes["order_status"] == "delivered"
if cats_choisies:
    ids_cat = articles.loc[articles["categorie"].isin(cats_choisies), "order_id"].unique()
    masque &= commandes["order_id"].isin(ids_cat)

cmd = commandes[masque]
art = articles[articles["order_id"].isin(cmd["order_id"])]
if cats_choisies:
    art = art[art["categorie"].isin(cats_choisies)]
pay = paiements[paiements["order_id"].isin(cmd["order_id"])]

st.sidebar.caption(f"{len(cmd):,} commandes sélectionnées".replace(",", " "))

if cmd.empty:
    st.warning("Aucune commande ne correspond à ces filtres.")
    st.stop()


# ---------------------------------------------------------------------------
# 3. En-tête et indicateurs clés
# ---------------------------------------------------------------------------
def fmt(x, decimales=0):
    return f"{x:,.{decimales}f}".replace(",", " ")



def a_retenir(*points):
    """Encadré de conclusions. Chiffres calculés sur toutes les commandes livrées (sans filtre)."""
    st.info("**💡 À retenir** — *sur l'ensemble des commandes livrées, sans filtre*\n\n"
            + "\n".join(f"- {p}" for p in points))


st.title("📦 Olist — Tableau de bord e-commerce")
st.caption("Analyse des commandes passées sur la place de marché brésilienne Olist (2016-2018).")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Chiffre d'affaires", f"R$ {fmt(cmd['montant_total'].sum())}")
k2.metric("Commandes", fmt(len(cmd)))
k3.metric("Panier moyen", f"R$ {fmt(cmd['montant_total'].mean(), 2)}")
k4.metric("Note moyenne", f"{cmd['note'].mean():.2f} / 5")
k5.metric("Livraisons en retard", f"{cmd['en_retard'].mean() * 100:.1f} %")

onglets = st.tabs(["📈 Ventes", "🛍️ Produits", "🗺️ Géographie", "🚚 Livraison & satisfaction",
                   "💳 Paiements", "📄 Données"])


# ---------------------------------------------------------------------------
# 4. Onglets d'analyse
# ---------------------------------------------------------------------------
with onglets[0]:
    st.subheader("Évolution mensuelle des ventes")
    par_mois = cmd.groupby("mois").agg(
        chiffre_affaires=("montant_total", "sum"), commandes=("order_id", "count")
    ).reset_index()
    indicateur = st.radio("Afficher", ["chiffre_affaires", "commandes"], horizontal=True,
                          format_func=lambda c: "Chiffre d'affaires (R$)" if c == "chiffre_affaires" else "Nombre de commandes")
    fig = px.line(par_mois, x="mois", y=indicateur, markers=True,
                  labels={"mois": "Mois", indicateur: ""})
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    par_jour = cmd["order_purchase_timestamp"].dt.day_of_week.map(dict(enumerate(jours)))
    c1.plotly_chart(
        px.histogram(x=par_jour, category_orders={"x": jours}, title="Commandes par jour de la semaine",
                     labels={"x": "", "count": "Commandes"}),
        width="stretch")
    c2.plotly_chart(
        px.histogram(cmd, x=cmd["order_purchase_timestamp"].dt.hour, nbins=24,
                     title="Commandes par heure de la journée", labels={"x": "Heure"}),
        width="stretch")

    a_retenir(
        "**Forte croissance** : le chiffre d'affaires passe d'environ R$ 6,9 M en 2017 à R$ 8,5 M "
        "sur les 8 premiers mois de 2018 seulement.",
        "**Pic en novembre 2017** (7 289 commandes, R$ 1,15 M) : c'est l'effet du **Black Friday**. "
        "Les ventes se stabilisent ensuite autour de 6 000 à 7 000 commandes par mois en 2018.",
        "On achète surtout **en semaine** (le lundi est le jour le plus actif, 16 % des commandes) "
        "et **en journée** : 81 % des commandes sont passées entre 10 h et 22 h, avec un pic vers 16 h.",
        "➡️ Les campagnes marketing ont intérêt à cibler les débuts de semaine et les grands événements commerciaux.",
    )

with onglets[1]:
    st.subheader("Catégories de produits")
    n = st.slider("Nombre de catégories à afficher", 5, 30, 10)
    par_cat = art.groupby("categorie").agg(
        chiffre_affaires=("price", "sum"), articles_vendus=("order_item_id", "count"),
        note_moyenne=("note", "mean"), prix_moyen=("price", "mean"),
    ).sort_values("chiffre_affaires", ascending=False)

    c1, c2 = st.columns(2)
    top = par_cat.head(n).reset_index()
    c1.plotly_chart(px.bar(top, x="chiffre_affaires", y="categorie", orientation="h",
                           title=f"Top {n} par chiffre d'affaires (R$)",
                           labels={"chiffre_affaires": "R$", "categorie": ""})
                    .update_yaxes(autorange="reversed"), width="stretch")
    top_vol = par_cat.sort_values("articles_vendus", ascending=False).head(n).reset_index()
    c2.plotly_chart(px.bar(top_vol, x="articles_vendus", y="categorie", orientation="h",
                           title=f"Top {n} par nombre d'articles vendus",
                           labels={"articles_vendus": "Articles", "categorie": ""})
                    .update_yaxes(autorange="reversed"), width="stretch")

    st.markdown("**Catégories les moins bien notées** (au moins 50 articles vendus)")
    st.dataframe(par_cat[par_cat["articles_vendus"] >= 50].sort_values("note_moyenne").head(n)
                 .style.format({"chiffre_affaires": "{:,.0f}", "note_moyenne": "{:.2f}", "prix_moyen": "{:.2f}"}),
                 width="stretch")

    a_retenir(
        "**Santé & beauté** est la catégorie qui rapporte le plus (R$ 1,23 M), devant **montres & cadeaux** "
        "(R$ 1,17 M) et **linge de maison** (*bed bath table*, R$ 1,02 M).",
        "**Linge de maison** est la catégorie la plus vendue en volume (près de 11 000 articles) mais pas la plus "
        "rentable : ses produits sont moins chers. À l'inverse, montres & cadeaux vend moins mais plus cher.",
        "Les ventes sont concentrées : **10 catégories sur 74 font 62 % du chiffre d'affaires**.",
        "**Les meubles de bureau** (*office furniture*) sont les moins bien notés (3,51 / 5 en moyenne), "
        "sans doute à cause de produits lourds, plus difficiles à livrer et à monter.",
    )

with onglets[2]:
    st.subheader("Répartition géographique")
    par_etat = cmd.groupby("customer_state").agg(
        commandes=("order_id", "count"), chiffre_affaires=("montant_total", "sum"),
        delai_moyen=("delai_livraison_j", "mean"), note_moyenne=("note", "mean"),
    ).reset_index().sort_values("commandes", ascending=False)

    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(par_etat, x="customer_state", y="commandes",
                           title="Commandes par État du client",
                           labels={"customer_state": "État", "commandes": "Commandes"}),
                    width="stretch")
    c2.plotly_chart(px.bar(par_etat.sort_values("delai_moyen"), x="customer_state", y="delai_moyen",
                           title="Délai moyen de livraison par État (jours)",
                           labels={"customer_state": "État", "delai_moyen": "Jours"}),
                    width="stretch")
    a_retenir(
        "**São Paulo (SP) représente à lui seul 42 % des commandes**. Avec Rio (RJ, 13 %) et le Minas Gerais "
        "(MG, 12 %), le Sud-Est fait plus des deux tiers des ventes.",
        "Le délai de livraison dépend fortement de la distance : **8 jours en moyenne à São Paulo**, "
        "contre **26 à 29 jours** dans les États du Nord (Amazonas, Amapá, Roraima).",
        "Rio de Janeiro est un cas particulier : un délai élevé (15 jours) pour un grand marché, "
        "et une note moyenne inférieure à la moyenne nationale (3,97 contre 4,16 / 5).",
        "➡️ Ouvrir des entrepôts ou recruter des vendeurs hors de São Paulo raccourcirait les délais.",
    )

with onglets[3]:
    st.subheader("Les retards de livraison font-ils baisser la note ?")
    livrees = cmd.dropna(subset=["retard_j", "note"])
    c1, c2 = st.columns(2)
    comp = livrees.groupby("en_retard")["note"].mean().reset_index()
    comp["statut"] = comp["en_retard"].map({True: "En retard", False: "À l'heure"})
    c1.plotly_chart(px.bar(comp, x="statut", y="note", text_auto=".2f",
                           title="Note moyenne selon le respect du délai",
                           labels={"statut": "", "note": "Note moyenne"}, range_y=[0, 5]),
                    width="stretch")

    tranches = pd.cut(livrees["delai_livraison_j"], [-1, 7, 14, 21, 30, 1000],
                      labels=["≤ 7 j", "8-14 j", "15-21 j", "22-30 j", "> 30 j"])
    par_tranche = livrees.groupby(tranches, observed=True)["note"].mean().reset_index()
    c2.plotly_chart(px.bar(par_tranche, x="delai_livraison_j", y="note", text_auto=".2f",
                           title="Note moyenne selon le délai de livraison",
                           labels={"delai_livraison_j": "Délai", "note": "Note moyenne"}, range_y=[0, 5]),
                    width="stretch")

    st.plotly_chart(px.histogram(cmd.dropna(subset=["note"]), x="note", nbins=5,
                                 title="Répartition des notes clients", labels={"note": "Note (1 à 5)"}),
                    width="stretch")

    a_retenir(
        "**Oui, les retards font nettement baisser la note** : 4,29 / 5 pour une commande livrée à l'heure, "
        "contre **2,27 / 5** pour une commande en retard.",
        "Plus la livraison est longue, plus la note baisse : **4,41 / 5** pour une livraison en 7 jours ou moins, "
        "**3,49** entre 22 et 30 jours, et **2,18** au-delà de 30 jours.",
        "Seulement **6,7 % des commandes arrivent en retard**. En moyenne, Olist annonce une date très prudente : "
        "les colis arrivent environ **12 jours avant** la date estimée (délai réel moyen : 12 jours).",
        "Les clients sont globalement satisfaits : **59 % de notes à 5 étoiles**, mais près de **10 % de notes à 1 étoile**.",
        "➡️ La logistique est le principal levier pour améliorer la satisfaction client.",
    )

with onglets[4]:
    st.subheader("Moyens de paiement")
    c1, c2 = st.columns(2)
    par_type = pay.groupby("payment_type")["payment_value"].agg(["count", "sum"]).reset_index()
    c1.plotly_chart(px.pie(par_type, names="payment_type", values="count", hole=0.4,
                           title="Part des paiements par type"), width="stretch")
    cartes = pay[pay["payment_type"] == "credit_card"]
    c2.plotly_chart(px.histogram(cartes, x="payment_installments",
                                 title="Nombre de mensualités (carte de crédit)",
                                 labels={"payment_installments": "Mensualités"}),
                    width="stretch")

    a_retenir(
        "La **carte de crédit** domine (74 % des paiements), suivie du **boleto** (19 %), "
        "un bon de paiement typiquement brésilien réglé en espèces ou en ligne.",
        "**Les deux tiers des paiements par carte sont étalés** sur plusieurs mensualités "
        "(3 en médiane) : le paiement en plusieurs fois est une habitude très répandue au Brésil.",
        "➡️ Proposer le paiement fractionné est indispensable pour vendre sur ce marché.",
    )

with onglets[5]:
    st.subheader("Données filtrées (une ligne par commande)")
    colonnes = ["order_id", "order_purchase_timestamp", "order_status", "customer_state",
                "nb_articles", "montant_total", "note", "delai_livraison_j", "retard_j"]
    st.dataframe(cmd[colonnes], width="stretch", hide_index=True)
    st.download_button("⬇️ Télécharger en CSV", cmd[colonnes].to_csv(index=False).encode("utf-8"),
                       "olist_commandes_filtrees.csv", "text/csv")
