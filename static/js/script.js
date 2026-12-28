
function searchPlaces() {
    let input = document.getElementById("search")
        .value.toLowerCase();

    let cards = document.querySelectorAll(".destination-card");

    cards.forEach(function(card) {
        let name = card.querySelector("h2")
            .textContent.toLowerCase();

        card.style.display = name.includes(input)
            ? "block"
            : "none";
    });
}
