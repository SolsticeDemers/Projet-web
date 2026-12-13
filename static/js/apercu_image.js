/**
 * Permet de visualiser l'image sélectionnée avant d'enregistrer la modification du produit
 * */

"use strict"

const champImage = document.getElementById("image");
const apercu = document.getElementById("apercu-image");
const btnRetirer = document.getElementById("retirer-image");

champImage.addEventListener("change", () => {
    const fichier = champImage.files[0];

    if (fichier) {
        apercu.src = URL.createObjectURL(fichier);
        btnRetirer.classList.remove("d-none");
    } else {
        apercu.src = apercu.getAttribute("data-img-initiale");
        btnRetirer.classList.add("d-none");
    }
});

btnRetirer.addEventListener("click", () => {
    champImage.value = "";
    apercu.src = apercu.getAttribute("data-img-initiale");
    btnRetirer.classList.add("d-none");
});