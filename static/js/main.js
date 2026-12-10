document.addEventListener('DOMContentLoaded', function () {
    var menuToggle = document.getElementById('menuToggle');
    var sidebarNav = document.getElementById('sidebarNav');

    if (menuToggle && sidebarNav) {
        menuToggle.addEventListener('click', function () {
            var isOpen = sidebarNav.classList.toggle('is-open');
            menuToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        });
    }
});
