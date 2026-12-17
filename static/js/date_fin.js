/**
 * Permet d'afficher le champ de date de fin de l'enchère seulement quand le statut
 * enchère est sélectionner dans l'ajout de produit
 */

"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const ID_ENCHERE = "2";
    const bloc = document.getElementById("bloc-date-fin");
    const input = bloc.querySelector("input");
    const radios = document.querySelectorAll('input[name="id_statut"]');

    function majDateFin() {
        const choisi = document.querySelector('input[name="id_statut"]:checked');
        const estEnchere = choisi !== null && choisi.value === ID_ENCHERE;

        bloc.classList.toggle("d-none", !estEnchere);
        input.required = estEnchere;
    }

    radios.forEach(radio => radio.addEventListener("change", majDateFin));
    majDateFin();
});