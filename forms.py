from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from datetime import date
from decimal import Decimal
from wtforms import DateField, StringField, TextAreaField, DecimalField, PasswordField
from wtforms import RadioField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Optional, NumberRange, Length, ValidationError


class AjouterProduitForm(FlaskForm):
    nom = StringField(
        "Nom",
        validators=[
            DataRequired(message="Le nom du produit est obligatoire."),
            Length(max=150, message="Le nom ne peut pas dépasser 150 caractères.")
        ]
    )
    description = TextAreaField(
        "Description",
        validators=[DataRequired(message="La description est obligatoire.")]
    )
    prix = DecimalField(
        "Prix",
        validators=[
            InputRequired(message="Le prix est obligatoire."),
            NumberRange(
                min=0,
                max=99999999.99,
                message="Le prix doit être entre 0 et 99 999 999,99 $."
            )
        ]
    )
    def validate_prix(self, champ):
        if champ.data is not None and champ.data != champ.data.quantize(Decimal("0.01")):
            raise ValidationError("Le prix ne peut avoir que 2 décimales maximum.")

    id_statut = RadioField(
        "Statut",
        coerce=int,
        validators=[InputRequired(message="Veuillez choisir un statut.")]
    )
    image = FileField(
        "Image du produit",
        validators=[
            Optional(),
            FileAllowed(["png", "jpg", "jpeg"], "Images PNG ou JPG seulement.")
        ]
    )

    date_fin = DateField(
    "Date de fin de l'enchère",
    format="%Y-%m-%d",
    validators=[Optional()]
    )

    def validate_date_fin(self, champ):
        if self.id_statut.data == 2 and champ.data is not None:
            if champ.data <= date.today():
                raise ValidationError("La date de fin doit être dans le futur.")

    def date_fin_est_valide(self):
        if self.id_statut.data == 2 and self.date_fin.data is None:
            self.date_fin.errors.append("La date de fin est obligatoire pour une enchère.")
            return False

        return True

    submit = SubmitField("Ajouter le produit")

class ArchiverProduitForm(FlaskForm):
    submit = SubmitField("Supprimer")

class PanierForm(FlaskForm):
    submit = SubmitField("Ajouter au panier")

class ModifierProfilForm(FlaskForm):
    nom = StringField(
        "Nom d'utilisateur",
        filters=[lambda valeur: valeur.strip() if valeur else ""],
        validators=[
            DataRequired(message="Le nom d'utilisateur est obligatoire.")
        ]
    )

    courriel = StringField(
        "Courriel",
        filters=[lambda valeur: valeur.strip() if valeur else ""],
        validators=[
            DataRequired(message="Le courriel est obligatoire.")
        ]
    )

    mdp_actuel = PasswordField("Mot de passe actuel")
    mdp1 = PasswordField("Nouveau mot de passe")
    mdp2 = PasswordField("Confirmer le nouveau mot de passe")

    image = FileField(
        "Image de profil",
        validators=[
            Optional(),
            FileAllowed(
                ["png", "jpg", "jpeg"],
                "Images PNG ou JPG seulement."
            )
        ]
    )

    submit = SubmitField("Modifier")
