
// Show messages for upcoming features
function showMessage(message) {
    alert(message);
}

// Open a selected CIVICFLOW module
function openModule(moduleName) {
    alert(
        moduleName +
        " module will be developed in the next phases of CIVICFLOW."
    );
}

// Search services
function searchServices() {
    const input = document.getElementById("serviceSearch");
    const cards = document.querySelectorAll(".service-card");
    const noResults = document.getElementById("noResults");

    const query = input.value.trim().toLowerCase();
    let visibleCount = 0;

    cards.forEach(function(card) {
        const cardText = card.innerText.toLowerCase();
        const matches = cardText.includes(query);

        card.style.display = matches ? "" : "none";

        if (matches) {
            visibleCount++;
        }
    });

    noResults.hidden = visibleCount > 0;
}

// Search when Enter key is pressed
document.addEventListener("DOMContentLoaded", function() {
    const input = document.getElementById("serviceSearch");

    if (input) {
        input.addEventListener("keydown", function(event) {
            if (event.key === "Enter") {
                searchServices();
            }
        });
    }
});
