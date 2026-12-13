import os
import logging
from decimal import Decimal, InvalidOperation

from forms import ArchiverProduitForm
from forms import AjouterProduitForm
from forms import PanierForm

from flask import Blueprint, abort, render_template, redirect
from flask import request, session, current_app, url_for

import bd


bp_produits = Blueprint('produits', __name__)


@bp_produits.route('/mes_encheres')
def mes_encheres():
    """Affiche les enchères en cours sur lesquelles l'utilisateur a misé"""

    if "id_utilisateur" not in session:
        return redirect(
            url_for("compte.authentification")
        )

    with bd.creer_curseur() as curseur:
        encheres = bd.get_encheres_utilisateur(
            curseur,
            session["id_utilisateur"]
        )

    for produit in encheres:
        nom_image = f"produit_{produit['id_produit']}.png"

        chemin_image = os.path.join(
            current_app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):
            produit["src"] = (
                current_app.config["ROUTE_IMAGES"]
                + nom_image
            )
        else:
            produit["src"] = url_for(
                "static",
                filename="images/default.png"
            )

    return render_template(
        "mes_encheres.jinja",
        encheres=encheres
    )


@bp_produits.route('/<int:id>', methods=['GET', 'POST'])
def details_produit(id):
    """Permet de voir les détails d'un produit"""

    form_archiver = ArchiverProduitForm()
    form_panier = PanierForm()

    with bd.creer_curseur() as curseur:
        produit = bd.get_produit_by_id(curseur, id)

        if produit is None:
            abort(404)

        vendeur = bd.get_vendeur(
            curseur,
            produit['id_vendeur']
        )

    nom_image = "produit_" + str(id) + ".png"

    chemin_image = os.path.join(
        current_app.config["CHEMIN_IMAGES"],
        nom_image
    )

    if "id_utilisateur" in session:
        est_connecte = True
    else:
        est_connecte = False

    if os.path.exists(chemin_image):
        img_source = (
            current_app.config["ROUTE_IMAGES"]
            + nom_image
        )
    else:
        img_source = url_for(
            "static",
            filename="images/default.png"
        )

    est_vendeur = False

    if (
        est_connecte
        and produit["id_vendeur"] == session["id_utilisateur"]
    ):
        est_vendeur = True

    est_disponible = False

    if produit["archive"] == False and produit["id_statut"] != 4:
        est_disponible = True

    return render_template(
        'produit_details.jinja',
        id=id,
        produit=produit,
        vendeur=vendeur,
        img_source=img_source,
        est_connecte=est_connecte,
        est_vendeur=est_vendeur,
        est_disponible=est_disponible,
        form_archiver=form_archiver,
        form=form_panier
    )


@bp_produits.route('/<int:id>/mise', methods=['GET', 'POST'])
def miser_produit(id):
    """Permet de miser sur un produit"""

    if "id_utilisateur" not in session:
        return redirect(
            url_for("compte.authentification")
        )

    erreur = ""

    with bd.creer_curseur() as curseur:

        if request.method == "POST":
            produit = bd.get_produit_pour_panier(
                curseur,
                id
            )

        else:
            produit = bd.get_produit_by_id(
                curseur,
                id
            )

        if produit is None:
            abort(404)

        if produit["id_statut"] != 2 or produit["archive"]:
            abort(400)

        vendeur = bd.get_vendeur(
            curseur,
            produit["id_vendeur"]
        )

        if (
            produit["id_vendeur"]
            == session["id_utilisateur"]
        ):
            erreur = (
                "Vous ne pouvez pas miser "
                "sur votre propre produit."
            )

        elif request.method == "POST":

            try:
                mise = Decimal(
                    request.form.get("mise", "").strip()
                )

            except InvalidOperation:
                mise = None

            if mise is None or not mise.is_finite():

                erreur = "Veuillez entrer une mise valide."

            elif mise <= Decimal(str(produit["prix"])):

                erreur = (
                    "La mise doit être supérieure "
                    "au prix actuel."
                )

            elif mise > Decimal("99999999.99"):

                erreur = "Le montant de la mise est trop élevé."

            elif mise != mise.quantize(Decimal("0.01")):

                erreur = (
                    "La mise doit avoir au maximum "
                    "deux décimales."
                )

            else:

                # Récupérer la meilleure mise avant
                # d'enregistrer la nouvelle.

                ancienne_mise = bd.get_mise_gagnante(
                    curseur,
                    id
                )

                # Enregistrer la nouvelle mise.

                bd.ajouter_mise(
                    curseur,
                    id,
                    session["id_utilisateur"],
                    mise
                )

                # Mettre à jour le prix du produit.

                bd.modifier_prix_produit(
                    curseur,
                    id,
                    mise
                )

                # Prévenir l'ancien meilleur enchérisseur
                # si sa mise a été dépassée.

                if ancienne_mise is not None:

                    if ancienne_mise["id_utilisateur"] != session["id_utilisateur"]:

                        bd.create_notif_surenchere(
                            curseur,
                            ancienne_mise["id_utilisateur"],
                            id,
                            mise
                        )

                return redirect(
                    url_for(
                        "produits.details_produit",
                        id=id
                    )
                )

    nom_image = "produit_" + str(id) + ".png"

    chemin_image = os.path.join(
        current_app.config["CHEMIN_IMAGES"],
        nom_image
    )

    if os.path.exists(chemin_image):

        img_source = (
            current_app.config["ROUTE_IMAGES"]
            + nom_image
        )

    else:

        img_source = url_for(
            "static",
            filename="images/default.png"
        )

    return render_template(
        "mise.jinja",
        produit=produit,
        vendeur=vendeur,
        img_source=img_source,
        erreur=erreur
    )


@bp_produits.route("/ajouter_produit", methods=['GET', 'POST'])
def ajouter_produit():
    """Permet d'ajouter un produit"""

    if "id_utilisateur" not in session:
        abort(401)

    form = AjouterProduitForm()

    if request.method == "GET":
        form.id_statut.data = 1

    with bd.creer_curseur() as curseur:
        statuts = bd.get_statuts(curseur)

    form.id_statut.choices = [
        (s["id_statut"], s["nom_statut"])
        for s in statuts
    ]

    if form.validate_on_submit() and form.date_fin_est_valide():
        nom = request.form["nom"]
        description = request.form["description"]
        prix = float(request.form["prix"])
        id_statut = int(request.form["id_statut"])
        date_fin = form.date_fin.data if id_statut == 2 else None
        image = request.files.get("image")

        with bd.creer_curseur() as curseur:
            id_produit = bd.ajouter_produit(
                curseur,
                session["id_utilisateur"],
                nom,
                description,
                prix,
                id_statut,
                date_fin
            )

        if image and image.filename:
            nom_image = f"produit_{id_produit}.png"

            chemin = os.path.join(
                current_app.config["CHEMIN_IMAGES"],
                nom_image
            )

            image.save(chemin)

        return redirect(
            url_for(
                "produits.details_produit",
                id=id_produit
            )
        )

    return render_template(
        "ajouter_produit.jinja",
        form=form
    )


@bp_produits.route("/<int:id>/archiver", methods=['POST'])
def archiver_produit(id):
    """Permet d'archiver un produit"""

    if "id_utilisateur" not in session:
        abort(401)

    form = ArchiverProduitForm()

    if not form.validate_on_submit():
        abort(400)

    with bd.creer_curseur() as curseur:
        produit = bd.get_produit_by_id(curseur, id)

        if produit is None:
            abort(404)

        if produit['id_vendeur'] != session['id_utilisateur']:
            abort(403)

        bd.archiver_produit(
            curseur,
            id
        )

    return redirect(
        url_for("compte.profil")
    )


@bp_produits.route("/<int:id>/modifier", methods=['GET', 'POST'])
def modifier_produit(id):
    """Permet de modifier un produit"""

    if "id_utilisateur" not in session:
        abort(401)

    with bd.creer_curseur() as curseur:
        produit = bd.get_produit_by_id(
            curseur,
            id
        )

        statuts = bd.get_statuts(
            curseur
        )

    if produit is None:
        abort(404)

    if produit['id_vendeur'] != session['id_utilisateur']:
        abort(403)

    if produit['id_statut'] == 4:
        abort(403, "Un produit vendu ne peut pas être modifié.")

    nom_image = f"produit_{id}.png"

    chemin_image = os.path.join(
        current_app.config["CHEMIN_IMAGES"],
        nom_image
    )

    form = AjouterProduitForm()

    form.id_statut.choices = [
        (
            statut['id_statut'],
            statut['nom_statut']
        )
        for statut in statuts
    ]

    if request.method == 'GET':
        form.nom.data = produit['nom']
        form.description.data = produit['description']
        form.prix.data = produit['prix']
        form.id_statut.data = produit['id_statut']
        form.date_fin.data = produit['date_fin']

    if form.validate_on_submit() and form.date_fin_est_valide():

        id_statut = int(request.form["id_statut"])
        date_fin = form.date_fin.data if id_statut == 2 else None

        with bd.creer_curseur() as curseur:
            bd.modifier_produit(
                curseur,
                id,
                request.form["nom"],
                request.form["description"],
                float(request.form["prix"]),
                id_statut,
                date_fin
            )

        image = request.files.get("image")

        if image and image.filename:
            image.save(
                chemin_image
            )

        return redirect(
            url_for(
                "produits.details_produit",
                id=id
            )
        )

    if os.path.exists(chemin_image):
        img_source = (
            current_app.config["ROUTE_IMAGES"]
            + nom_image
        )
    else:
        img_source = url_for(
            "static",
            filename="images/default.png"
        )

    return render_template(
        "modifier_produit.jinja",
        form=form,
        produit=produit,
        img_source=img_source
    )


@bp_produits.route('/transactions')
def transactions():
    """Affiche l'historique des transactions"""

    if "id_utilisateur" not in session:
        return redirect(
            url_for("compte.authentification")
        )

    id_utilisateur = session["id_utilisateur"]
    tri = request.args.get("tri", "recent")

    with bd.creer_curseur() as curseur:
        achats = bd.get_historique_achats(
            curseur,
            id_utilisateur,
            tri
        )

        encheres = bd.get_historique_encheres(
            curseur,
            id_utilisateur,
            tri
        )

        echanges = bd.get_historique_echanges(
            curseur,
            id_utilisateur
        )

        propositions = bd.get_proposition_echanges(
            curseur,
            id_utilisateur
            )

    afficher_images(achats)
    afficher_images(encheres)

    produits_echanges = []
    proposition_echange =[]

    for echange in echanges:
        produit_demande = {
            "id_produit": echange["id_produit_demande"],
            "nom": echange["nom_produit_demande"]
        }

        produit_offert = None

        if echange["id_produit_offert"] is not None:
            produit_offert = {
                "id_produit": echange["id_produit_offert"],
                "nom": echange["nom_produit_offert"]
            }

        if echange["id_offrant"] == id_utilisateur:
            echange["produit_propose"] = produit_offert
            echange["produit_autre"] = produit_demande
        else:
            echange["produit_propose"] = produit_demande
            echange["produit_autre"] = produit_offert

        produits_echanges.append(produit_demande)

        if produit_offert is not None:
            produits_echanges.append(produit_offert)

    for proposition in propositions:
        produit_demande = {
            "id_produit": proposition["id_produit_demande"],
            "nom": proposition["nom_produit_demande"]
        }

        produit_offert = None

        if proposition["id_produit_offert"] is not None:
            produit_offert = {
                "id_produit": proposition["id_produit_offert"],
                "nom": proposition["nom_produit_offert"]
            }

        proposition["produit_propose"] = produit_offert
        proposition["produit_autre"] = produit_demande
       

        proposition_echange.append(produit_demande)

        if produit_offert is not None:
            proposition_echange.append(produit_offert)

    afficher_images(produits_echanges)
    afficher_images(proposition_echange)


    return render_template(
        "historique.jinja",
        achats=achats,
        encheres=encheres,
        echanges=echanges,
        propositions = propositions,
        tri=tri
    )


def afficher_images(produits):

    for produit in produits:
        nom_image = f"produit_{produit['id_produit']}.png"

        chemin_image = os.path.join(
            current_app.config["CHEMIN_IMAGES"],
            nom_image
        )

        if os.path.exists(chemin_image):
            produit["src"] = (
                current_app.config["ROUTE_IMAGES"]
                + nom_image
            )
        else:
            produit["src"] = url_for(
                "static",
                filename="images/default.png"
            )