import os

from flask import (
    Flask, render_template, request, session, make_response, url_for
)
import bd
from compte import bp_compte
from produits import bp_produits
from panier import bp_panier
from forms import PanierForm
from api import bp_api
from notification import bp_notification


app = Flask(__name__, static_url_path='')
app.register_blueprint(bp_compte, url_prefix='/compte')
app.register_blueprint(bp_produits, url_prefix='/produits')
app.register_blueprint(bp_panier, url_prefix='/panier')
app.register_blueprint(bp_api, url_prefix='/api')
app.register_blueprint(bp_notification, url_prefix='/notification')
app.secret_key = os.getenv("SECRET_SESSION")

app.config["ROUTE_IMAGES"] = "/images/utils/"

app.config["CHEMIN_IMAGES"] = os.path.join(
    app.root_path,
    "static",
    "images",
    "utils"
)


@app.before_request
def verifier_encheres_terminees():
    """Vérifie les enchères terminées
    et crée les notifications"""

    with bd.creer_curseur() as curseur:

        encheres = bd.get_encheres_terminees(
            curseur
        )

        for produit in encheres:

            mise_gagnante = bd.get_mise_gagnante(
                curseur,
                produit["id_produit"]
            )

            if mise_gagnante is not None:

                id_notification = bd.create_notif_gagnant(
                    curseur,
                    mise_gagnante["id_utilisateur"]
                )

                bd.create_notif_enchere(
                    curseur,
                    id_notification,
                    produit["id_produit"]
                )

            id_notification_proprio = (
                bd.create_notif_proprietaire_enchere(
                    curseur,
                    produit["id_vendeur"]
                )
            )

            bd.create_notif_enchere(
                curseur,
                id_notification_proprio,
                produit["id_produit"]
            )

            bd.marquer_vendu(
                curseur,
                produit["id_produit"]
            )


@app.route("/")
def index():
    """Affiche la page d'accueil"""

    with bd.creer_curseur() as curseur:
        nouveaux_produits = bd.get_nouveaux_produits(curseur)
        vendeurs = bd.get_utilisateurs_populaires(curseur)
        produit_du_jour = bd.get_produit_aleatoire(curseur)
        produits_aleatoires = bd.get_produits_aleatoires(curseur)

        encheres_futures = bd.get_enchere_future(curseur)

    for vendeur in vendeurs:

        nom_image = f"vendeur_{vendeur['id_utilisateur']}.png"

        if os.path.exists(
            os.path.join(app.config["CHEMIN_IMAGES"], nom_image)
        ):
            vendeur["src"] = app.config["ROUTE_IMAGES"] + nom_image
        else:
            vendeur["src"] = url_for(
                "static",
                filename="images/default_user.png"
            )

    for produit in nouveaux_produits:

        produit["src"] = None

        nom_image = (
            "produit_"
            + str(produit["id_produit"])
            + ".png"
        )

        chemin_image = os.path.join(
            app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):

            produit["src"] = (
                app.config["ROUTE_IMAGES"]
                + nom_image
            )

    for produit in encheres_futures:

        produit["src"] = None

        nom_image = (
            "produit_"
            + str(produit["id_produit"])
            + ".png"
        )

        chemin_image = os.path.join(
            app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):

            produit["src"] = (
                app.config["ROUTE_IMAGES"]
                + nom_image
            )

    for produit in produits_aleatoires:

        produit["src"] = None

        nom_image = (
            "produit_"
            + str(produit["id_produit"])
            + ".png"
        )

        chemin_image = os.path.join(
            app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):

            produit["src"] = (
                app.config["ROUTE_IMAGES"]
                + nom_image
            )

    if produit_du_jour is not None:

        produit_du_jour["src"] = None

        nom_image = (
            "produit_"
            + str(produit_du_jour["id_produit"])
            + ".png"
        )

        chemin_image = os.path.join(
            app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):

            produit_du_jour["src"] = (
                app.config["ROUTE_IMAGES"]
                + nom_image
            )

    response = make_response(
        render_template(
            "index.jinja",
            titre="Accueil",
            nouveaux_produits=nouveaux_produits,
            encheres_futures=encheres_futures,
            vendeurs=vendeurs,
            produit_du_jour=produit_du_jour,
            produits_aleatoires=produits_aleatoires,
            nav_transparente=True
        )
    )

    response.set_cookie('mode_echange', 'False')

    return response


@app.route("/produits/recherche")
def recherche_produits():
    """Permet de rechercher, filtrer et trier les produits"""

    mot_cle = request.args.get(
        "mot_cle",
        ""
    )

    prix_min = request.args.get(
        "prix_min",
        type=float
    )

    prix_max = request.args.get(
        "prix_max",
        type=float
    )

    tri = request.args.get(
        "tri",
        "nom_ASC"
    )

    statut = request.args.get(
        "statut",
        0,
        type=int
    )

    page = request.args.get(
        "page",
        1,
        type=int
    )

    if statut not in (0, 1, 2, 3):
        statut = 0

    if page is None or page < 1:
        page = 1

    prix_min_affichage = prix_min
    prix_max_affichage = prix_max

    if prix_min is None:
        prix_min = 0

    if prix_max is None:
        prix_max = 999999999

    if prix_max < prix_min:
        prix_max = prix_min
        prix_max_affichage = prix_min

    if tri == "nom_DESC":

        trier_par = "nom"
        ordre = "DESC"

    elif tri == "prix_ASC":

        trier_par = "prix"
        ordre = "ASC"

    elif tri == "prix_DESC":

        trier_par = "prix"
        ordre = "DESC"

    else:

        trier_par = "nom"
        ordre = "ASC"

    limite = 12

    offset = (page - 1) * limite

    with bd.creer_curseur() as curseur:

        if not mot_cle:

            produits = bd.get_produits(
                curseur,
                prix_min,
                prix_max,
                limite,
                offset,
                trier_par,
                ordre,
                statut
            )

        else:

            produits = bd.get_produits_recherche_filtre(
                curseur,
                mot_cle,
                prix_min,
                prix_max,
                limite,
                offset,
                trier_par,
                ordre,
                statut
            )

    if produits is None:
        produits = []

    for produit in produits:

        produit["src"] = None

        nom_image = (
            "produit_"
            + str(produit["id_produit"])
            + ".png"
        )

        chemin_image = os.path.join(
            app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):

            produit["src"] = (
                app.config["ROUTE_IMAGES"]
                + nom_image
            )

    return render_template(
        "recherche.jinja",
        titre="Recherche de produits",
        produits=produits,
        mot_cle=mot_cle,
        prix_min=prix_min_affichage,
        prix_max=prix_max_affichage,
        tri=tri,
        statut=statut,
        page=page,
        limite=limite
    )


@app.context_processor
def compter_nb_articles():
    """Ajoute le nombre d'articles du panier à tous les gabarits"""

    nb_articles = 0

    if "id_utilisateur" in session:

        with bd.creer_curseur() as curseur:

            nb_articles = bd.get_nb_articles_panier(
                curseur,
                session["id_utilisateur"]
            )

    return {
        "nb_articles": nb_articles,
        "form_panier": PanierForm()
    }


@app.errorhandler(400)
def erreur_400(e):
    return render_template(
        "erreur.jinja",
        titre="Erreur 400",
        code=400,
        message="La requête est invalide"
    ), 400


@app.errorhandler(401)
def erreur_401(e):
    return render_template(
        "erreur.jinja",
        titre="Erreur 401",
        code=401,
        message="Vous devez être connecté pour accéder à cette page"
    ), 401


@app.errorhandler(403)
def erreur_403(e):
    return render_template(
        "erreur.jinja",
        titre="Erreur 403",
        code=403,
        message="Vous n'avez pas accès à cette page"
    ), 403


@app.errorhandler(404)
def erreur_404(e):
    return render_template(
        "erreur.jinja",
        titre="Erreur 404",
        code=404,
        message="La page demandée n'existe pas"
    ), 404


@app.errorhandler(500)
def erreur_500(e):
    return render_template(
        "erreur.jinja",
        titre="Erreur 500",
        code=500,
        message="Le serveur a rencontré une erreur"
    ), 500


if __name__ == "__main__":
    app.run(debug=True)