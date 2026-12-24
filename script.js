const pages = [...document.querySelectorAll(".page")];
const tabs = [...document.querySelectorAll("nav a")];

function showPage(pageName) {
    if (pageName === "contact") {
        pageName = "about";
    }
    const targetName = pages.some((page) => page.id === pageName) ? pageName : "home";

    pages.forEach((page) => {
        page.classList.toggle("active", page.id === targetName);
    });

    tabs.forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.page === targetName || tab.hash === `#${targetName}`);
    });
}

window.addEventListener("hashchange", () => {
    showPage(window.location.hash.slice(1));
});

const resizableFrames = [...document.querySelectorAll("#projects iframe, #about iframe")];

window.addEventListener("message", (event) => {
    const frame = resizableFrames.find((item) => item.contentWindow === event.source);
    if (!frame || event.data?.type !== "content-height" ||
        !Number.isFinite(event.data.height) || event.data.height <= 0) {
        return;
    }

    frame.style.height = `${Math.max(390, event.data.height)}px`;
});

showPage(window.location.hash.slice(1));
