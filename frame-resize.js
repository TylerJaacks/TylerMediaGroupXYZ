const embeddedPage = document.querySelector(".page");

const resizeObserver = new ResizeObserver(() => {
    window.parent.postMessage({
        type: "content-height",
        height: Math.ceil(embeddedPage.getBoundingClientRect().height)
    }, "*");
});

resizeObserver.observe(embeddedPage);
