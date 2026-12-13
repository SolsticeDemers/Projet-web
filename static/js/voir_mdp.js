"use strict";

document.querySelectorAll(".bouton-oeil").forEach((bouton) => {
    bouton.addEventListener("click", () => {
        const champ = document.getElementById(bouton.dataset.cible);
        const cache = champ.type === "password";
        champ.type = cache ? "text" : "password";
        bouton.querySelector("i").className = cache ? "bi bi-eye-slash" : "bi bi-eye";
        bouton.setAttribute("aria-label", cache ? "Masquer le mot de passe" : "Afficher le mot de passe");
    });
});
