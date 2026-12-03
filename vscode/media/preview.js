// clatex pdf preview (webview side): continuous pages, fit to width, lazy rendering.
/* global pdfjsLib, acquireVsCodeApi */
(function () {
    const vscode = acquireVsCodeApi();
    const container = document.getElementById('pages');
    const msg = document.getElementById('msg');

    let doc = null;
    let pages = [];          // [{div, canvas, rendered: scale, task}]
    let zoom = 1;            // relative to fit width
    let current = 1;
    let programmatic = 0;    // time until scroll events come from us
    let loading = Promise.resolve();

    // the worker cannot be loaded cross-origin from the webview: use a blob
    const workerReady = fetch(window.PDFJS_WORKER).then((r) => r.text()).then((code) => {
        pdfjsLib.GlobalWorkerOptions.workerSrc = URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));
    });

    function pageWidth() {
        return Math.max(100, (document.documentElement.clientWidth - 24) * zoom);
    }

    function layout() {
        const w = pageWidth();
        for (const p of pages) {
            p.div.style.width = w + 'px';
            p.div.style.height = (w * p.ratio) + 'px';
        }
    }

    async function render(p) {
        const dpr = window.devicePixelRatio || 1;
        const w = pageWidth();
        const scale = w / p.width * dpr;
        if (p.rendered === scale || p.task) {
            return;
        }
        const page = await doc.getPage(p.num);
        const viewport = page.getViewport({ scale });
        const canvas = document.createElement('canvas');
        canvas.width = Math.floor(viewport.width);
        canvas.height = Math.floor(viewport.height);
        p.task = page.render({ canvasContext: canvas.getContext('2d'), viewport });
        try {
            await p.task.promise;
            p.div.replaceChildren(canvas);   // swap only when done: no flicker
            p.rendered = scale;
        } catch (e) {
            // cancelled
        }
        p.task = null;
    }

    function visiblePages() {
        const top = window.scrollY, bottom = top + window.innerHeight;
        return pages.filter((p) => {
            const t = p.div.offsetTop, b = t + p.div.offsetHeight;
            return b > top - window.innerHeight && t < bottom + window.innerHeight;
        });
    }

    function renderVisible() {
        visiblePages().forEach(render);
    }

    // page at 1/3 of the window height
    function pageAtView() {
        const y = window.scrollY + window.innerHeight / 3;
        for (const p of pages) {
            if (p.div.offsetTop + p.div.offsetHeight > y) {
                return p.num;
            }
        }
        return pages.length;
    }

    function goto(num) {
        const p = pages[num - 1];
        if (!p) {
            return;
        }
        current = num;
        programmatic = Date.now() + 400;
        window.scrollTo({ top: p.div.offsetTop - 8 });
        renderVisible();
    }

    async function load(data, page) {
        await workerReady;
        const scrollFrac = pages.length ? (window.scrollY - pages[current - 1].div.offsetTop) / pages[current - 1].div.offsetHeight : 0;
        let newDoc;
        try {
            newDoc = await pdfjsLib.getDocument({ data, isEvalSupported: false }).promise;
        } catch (e) {
            msg.textContent = 'Cannot read pdf: ' + e.message;
            return;
        }
        msg.textContent = '';
        // page sizes (beamer: all equal, but do not assume it)
        const sizes = [];
        for (let i = 1; i <= newDoc.numPages; i++) {
            const vp = (await newDoc.getPage(i)).getViewport({ scale: 1 });
            sizes.push([vp.width, vp.height]);
        }
        // render the new pages off screen first, then swap
        const old = doc;
        doc = newDoc;
        const newPages = sizes.map(([w, h], i) => {
            const div = document.createElement('div');
            div.className = 'page';
            div.dataset.num = i + 1;
            const p = { num: i + 1, div, width: w, ratio: h / w, rendered: 0, task: null };
            // keep the old image until the new one is rendered
            const prev = pages[i];
            if (prev && prev.div.firstChild) {
                div.appendChild(prev.div.firstChild);
            }
            return p;
        });
        pages.forEach((p) => p.task && p.task.cancel());
        pages = newPages;
        container.replaceChildren(...pages.map((p) => p.div));
        layout();
        const target = Math.min(page || current, pages.length) || 1;
        if (page && page !== current) {
            goto(target);
        } else {
            current = target;
            programmatic = Date.now() + 400;
            const p = pages[target - 1];
            window.scrollTo({ top: p.div.offsetTop + scrollFrac * p.div.offsetHeight });
        }
        renderVisible();
        if (old) {
            old.destroy();
        }
    }

    window.addEventListener('message', (e) => {
        const m = e.data;
        if (m.type === 'load') {
            loading = loading.then(() => load(m.data, m.page));
        } else if (m.type === 'goto') {
            loading.then(() => goto(m.page));
        }
    });

    let scrollTimer = null;
    window.addEventListener('scroll', () => {
        clearTimeout(scrollTimer);
        scrollTimer = setTimeout(() => {
            renderVisible();
            const num = pageAtView();
            if (num !== current) {
                current = num;
                vscode.postMessage({ type: 'page', page: num, user: Date.now() > programmatic });
            }
        }, 80);
    });

    let resizeTimer = null;
    window.addEventListener('resize', () => {
        const num = current;
        layout();
        programmatic = Date.now() + 400;
        goto(num);
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(renderVisible, 150);
    });

    container.addEventListener('dblclick', (e) => {
        const div = e.target.closest('.page');
        if (div) {
            vscode.postMessage({ type: 'reveal', page: Number(div.dataset.num) });
        }
    });

    function setZoom(z) {
        const num = pageAtView();
        zoom = Math.min(4, Math.max(0.25, z));
        layout();
        goto(num);
    }

    window.addEventListener('wheel', (e) => {
        if (e.ctrlKey) {
            e.preventDefault();
            setZoom(zoom * (e.deltaY < 0 ? 1.1 : 1 / 1.1));
        }
    }, { passive: false });

    window.addEventListener('keydown', (e) => {
        if (e.ctrlKey || e.metaKey || e.altKey) {
            return;
        }
        if (e.key === '+' || e.key === '=') {
            setZoom(zoom * 1.2);
        } else if (e.key === '-') {
            setZoom(zoom / 1.2);
        } else if (e.key === '0') {
            setZoom(1);
        } else if (e.key === 'ArrowRight' || e.key === 'n' || e.key === 'j') {
            goto(Math.min(current + 1, pages.length));
            vscode.postMessage({ type: 'page', page: current, user: true });
        } else if (e.key === 'ArrowLeft' || e.key === 'p' || e.key === 'k') {
            goto(Math.max(current - 1, 1));
            vscode.postMessage({ type: 'page', page: current, user: true });
        }
    });

    vscode.postMessage({ type: 'ready' });
})();
