document.addEventListener('DOMContentLoaded', function () {
    function forEachNode(nodeList, callback) {
        Array.prototype.forEach.call(nodeList, callback);
    }

    function findParentByClass(el, className) {
        var current = el;
        while (current && current !== document) {
            if (current.classList && current.classList.contains(className)) {
                return current;
            }
            current = current.parentNode;
        }
        return null;
    }

    var menuToggle = document.getElementById('menuToggle');
    var sidebarNav = document.getElementById('sidebarNav');

    if (menuToggle && sidebarNav) {
        menuToggle.addEventListener('click', function () {
            var isOpen = sidebarNav.classList.toggle('is-open');
            menuToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        });

        document.addEventListener('keydown', function (event) {
            var key = event.key || event.keyCode;
            if (
                (key === 'Escape' || key === 'Esc' || key === 27) &&
                sidebarNav.classList.contains('is-open')
            ) {
                sidebarNav.classList.remove('is-open');
                menuToggle.setAttribute('aria-expanded', 'false');
            }
        });
    }

    var flashMessages = document.querySelectorAll('.flash-message');
    forEachNode(flashMessages, function (alertEl) {
        var closeBtn = alertEl.querySelector('.flash-close');
        var removeAlert = function () {
            alertEl.classList.add('is-hidden');
            setTimeout(function () {
                if (alertEl.parentNode) {
                    alertEl.parentNode.removeChild(alertEl);
                }
            }, 200);
        };

        if (closeBtn) {
            closeBtn.addEventListener('click', removeAlert);
        }

        setTimeout(removeAlert, 6000);
    });

    var faqQuestions = document.querySelectorAll('.faq-question');
    forEachNode(faqQuestions, function (button) {
        button.addEventListener('click', function () {
            var item = findParentByClass(button, 'faq-item');
            if (!item) {
                return;
            }
            var isOpen = item.classList.toggle('is-open');
            button.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        });
    });

    var selectAllBoxes = document.querySelectorAll('.js-select-all');
    forEachNode(selectAllBoxes, function (master) {
        master.addEventListener('change', function () {
            var selector = master.getAttribute('data-target');
            if (!selector) {
                return;
            }
            var checkboxes = document.querySelectorAll(selector);
            forEachNode(checkboxes, function (cb) {
                cb.checked = master.checked;
            });
        });
    });
});
