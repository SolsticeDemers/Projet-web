from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    session,
    abort,
    make_response,
    url_for
)

import bd

from compte import (
    echange,
    enchere,
    notification as afficher_notifications
)


bp_notification = Blueprint('notification', __name__)


@bp_notification.route("/faire_echange/<int:id_produit>")
def faire_echange(id_produit):
    """Permet de commencer une proposition d'échange"""

    if "id_utilisateur" not in session:

        return redirect(
            url_for("compte.authentification")
        )

    with bd.creer_curseur() as curseur:

        produit = bd.get_produit_by_id(
            curseur,
            id_produit
        )

        if produit is None:
            abort(404)

        if produit["id_statut"] != 3 or produit["archive"]:
            abort(400)

        if produit["id_vendeur"] == session["id_utilisateur"]:
            abort(403)

    session["id_produit_echange"] = id_produit

    response = make_response(
        redirect(
            url_for("compte.profil"),
            code=303
        )
    )

    response.set_cookie("mode_echange", "True")

    return response


def charger_produits_echange(
    curseur,
    id_produit_demande,
    id_produit_offert,
    verrouiller=False
):
    """Récupère les deux produits concernés par un échange"""

    if id_produit_demande == id_produit_offert:
        abort(400)

    produits = {}

    # Toujours récupérer les produits dans le même ordre
    # afin de réduire les risques de conflits simultanés.

    for id_produit in sorted(
        [id_produit_demande, id_produit_offert]
    ):

        if verrouiller:

            produit = bd.get_produit_pour_panier(
                curseur,
                id_produit
            )

        else:

            produit = bd.get_produit_by_id(
                curseur,
                id_produit
            )

        if produit is None:
            abort(404)

        produits[id_produit] = produit

    return (
        produits[id_produit_demande],
        produits[id_produit_offert]
    )


@bp_notification.route(
    "/creer_echange/<int:id_produit_offert>",
    methods=["GET", "POST"]
)
def creer_echange(id_produit_offert):
    """Permet de créer une proposition d'échange"""

    if "id_utilisateur" not in session:

        return redirect(
            url_for("compte.authentification")
        )

    message_erreur = ""

    if "id_produit_echange" not in session:

        message_erreur = (
            "Aucune proposition d'échange en cours "
            "ou votre proposition a déjà été envoyée."
        )

        return render_template(
            "faire_echange.jinja",
            nom_produit="",
            nom_proprio="",
            nom_produit_offert="",
            id_produit_offert="",
            message_erreur=message_erreur
        )

    id_utilisateur = session["id_utilisateur"]
    id_produit_echange = session["id_produit_echange"]

    with bd.creer_curseur() as curseur:

        produit_echange, produit_offert = (
            charger_produits_echange(
                curseur,
                id_produit_echange,
                id_produit_offert,
                verrouiller=request.method == "POST"
            )
        )

        # Vérifier que le produit demandé appartient
        # à un autre utilisateur.

        if produit_echange["id_vendeur"] == id_utilisateur:
            abort(403)

        # Vérifier que le produit offert appartient
        # bien à l'utilisateur connecté.

        if produit_offert["id_vendeur"] != id_utilisateur:
            abort(403)

        # Vérifier que le produit demandé est échangeable.

        if produit_echange["id_statut"] != 3:
            message_erreur = (
                "Ce produit n'est plus disponible "
                "pour un échange."
            )

        elif produit_echange["archive"]:
            message_erreur = (
                "Le produit demandé a été archivé."
            )

        # Vérifier que le produit offert est disponible.

        elif produit_offert["archive"]:
            message_erreur = (
                "Vous ne pouvez pas proposer "
                "un produit archivé."
            )

        elif produit_offert["id_statut"] == 4:
            message_erreur = (
                "Vous ne pouvez pas proposer "
                "un produit déjà vendu."
            )

        # Récupérer le propriétaire du produit demandé.

        proprio = bd.get_utilisateur_name(
            curseur,
            produit_echange["id_vendeur"]
        )

        if proprio is None:
            abort(404)

        nom_proprio = proprio["nom"]
        nom_produit = produit_echange["nom"]
        nom_produit_offert = produit_offert["nom"]

        # Vérifier si cette proposition existe déjà.

        echange_existant = bd.get_echange_existant(
            curseur,
            id_produit_echange,
            id_utilisateur,
            id_produit_offert
        )

        if echange_existant:

            message_erreur = (
                "Cette demande d'échange "
                "a déjà été effectuée."
            )

        # Afficher le formulaire ou les erreurs.

        if request.method == "GET" or message_erreur:

            return render_template(
                "faire_echange.jinja",
                nom_produit=nom_produit,
                nom_proprio=nom_proprio,
                nom_produit_offert=nom_produit_offert,
                id_produit_offert=id_produit_offert,
                message_erreur=message_erreur
            )

        # Enregistrer la proposition d'échange.

        id_echange = bd.create_echange(
            curseur,
            produit_echange["id_produit"],
            produit_echange["id_vendeur"],
            id_utilisateur,
            produit_offert["id_produit"]
        )

        # Créer une notification pour le propriétaire.

        id_notif = bd.create_notif(
            curseur,
            produit_echange["id_vendeur"]
        )

        # Associer la notification à l'échange.

        bd.create_notif_echange(
            curseur,
            id_echange,
            id_notif
        )

    response = make_response(
        redirect(
            url_for("produits.transactions"),
            code=303
        )
    )

    response.set_cookie(
        "mode_echange",
        "False"
    )

    session.pop(
        "id_produit_echange",
        None
    )

    return response


@bp_notification.route("/notification")
def notification():
    """Affiche toutes les notifications de l'utilisateur"""

    return afficher_notifications()


@bp_notification.route(
    "/accepter_echange/<int:id_echange>/<string:approuve>"
)
def accepter_echange(id_echange, approuve):
    """Permet d'accepter ou de refuser une proposition d'échange"""

    if "id_utilisateur" not in session:
        abort(401)

    if approuve not in ("oui", "non"):
        abort(400)

    id_utilisateur = session["id_utilisateur"]

    if approuve == "oui":
        reponse = 1

    else:
        reponse = 0

    with bd.creer_curseur() as curseur:

        # Verrouiller la proposition afin d'empêcher
        # son traitement simultané plusieurs fois.

        curseur.execute("""
            SELECT *
            FROM echange
            WHERE id_echange = %(id_echange)s
            FOR UPDATE
        """, {
            "id_echange": id_echange
        })

        proposition = curseur.fetchone()

        if proposition is None:
            abort(404)

        # Seul le destinataire peut répondre
        # à la proposition d'échange.

        if proposition["proprio"] != id_utilisateur:
            abort(403)

        # Vérifier si l'échange a déjà été traité.

        if proposition["approuver"] is not None:

            return redirect(
                url_for("notification.notification"),
                code=303
            )

        # Si l'échange est accepté, vérifier les produits
        # puis modifier leurs propriétaires.

        if reponse == 1:

            if proposition["produit_offert"] is None:
                abort(400)

            produit_demande, produit_offert = (
                charger_produits_echange(
                    curseur,
                    proposition["produit"],
                    proposition["produit_offert"],
                    verrouiller=True
                )
            )

            # Vérifier que les produits appartiennent
            # toujours aux propriétaires concernés.

            if produit_demande["id_vendeur"] != proposition["proprio"]:
                abort(400)

            if produit_offert["id_vendeur"] != proposition["id_utilisateur"]:
                abort(400)

            # Vérifier que les produits sont disponibles.

            if produit_demande["archive"]:
                abort(400)

            if produit_offert["archive"]:
                abort(400)

            if produit_demande["id_statut"] != 3:
                abort(400)

            if produit_offert["id_statut"] == 4:
                abort(400)

            # Donner le produit offert au propriétaire
            # du produit demandé.

            bd.update_produit_echange(
                curseur,
                proposition["produit_offert"],
                proposition["proprio"]
            )

            # Donner le produit demandé à l'utilisateur
            # qui a proposé l'échange.

            bd.update_produit_echange(
                curseur,
                proposition["produit"],
                proposition["id_utilisateur"]
            )

        # Enregistrer l'acceptation ou le refus.

        bd.update_offer(
            curseur,
            id_echange,
            reponse
        )

        # Prévenir l'utilisateur qui a proposé l'échange.

        id_notification = bd.create_notif_offrant(
            curseur,
            id_echange
        )

        bd.create_notif_echange(
            curseur,
            id_echange,
            id_notification
        )

    return redirect(
        url_for("notification.notification"),
        code=303
    )