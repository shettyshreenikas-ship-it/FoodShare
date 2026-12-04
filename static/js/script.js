
document.addEventListener("DOMContentLoaded", function () {
    // Automatically hide flash messages
    const messages = document.querySelectorAll(".flash");

    messages.forEach(function (message) {
        setTimeout(function () {
            message.style.transition = "opacity 0.5s";
            message.style.opacity = "0";
            setTimeout(() => message.remove(), 500);
        }, 4000);
    });

    // Prevent accidental repeated form submissions
    document.querySelectorAll("form").forEach(function (form) {
        form.addEventListener("submit", function () {
            const button = form.querySelector('button[type="submit"]');
            if (button) {
                button.disabled = true;
                button.style.opacity = "0.7";
                button.textContent = "Please wait...";
            }
        });
    });

    // Set the minimum expiry date to today
    const expiryInput = document.querySelector('input[name="expiry"]');
    if (expiryInput) {
        const today = new Date();
        const localDate = new Date(today.getTime() - today.getTimezoneOffset() * 60000);
        expiryInput.min = localDate.toISOString().split("T")[0];
    }
});
