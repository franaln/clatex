// PDF preview (pdf.js in a webview) synchronized with the .sl editor using the
// page -> line map written by clatex (.<name>.slmap next to the pdf).
const vscode = require('vscode');
const path = require('path');
const fs = require('fs');

const previews = new Map();   // pdf path -> Preview
let extUri;

function cfg() {
    return vscode.workspace.getConfiguration('clatex');
}

function pdfPath(file) {
    return path.join(path.dirname(file), path.basename(file, path.extname(file)) + '.pdf');
}

function mapPath(pdf) {
    return path.join(path.dirname(pdf), '.' + path.basename(pdf, '.pdf') + '.slmap');
}

function nonce() {
    let s = '';
    for (let i = 0; i < 32; i++) {
        s += 'abcdefghijklmnopqrstuvwxyz0123456789'[Math.floor(Math.random() * 36)];
    }
    return s;
}

class Preview {
    constructor(slFile, column) {
        this.slFile = slFile;
        this.pdf = pdfPath(slFile);
        this.map = [];          // [[page, line], ...] sorted by page
        this.page = 1;          // page shown in the preview
        this.mtime = 0;
        this.ready = false;

        const media = vscode.Uri.joinPath(extUri, 'media');
        this.panel = vscode.window.createWebviewPanel('clatex.preview', path.basename(this.pdf),
            { viewColumn: column, preserveFocus: true },
            { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [media] });
        this.panel.iconPath = vscode.Uri.joinPath(media, 'icon.svg');
        this.panel.webview.html = this.html(media);

        this.panel.webview.onDidReceiveMessage((m) => this.onMessage(m));
        this.panel.onDidDispose(() => this.dispose());

        // compilations outside VS Code (e.g. 'clatex -w')
        this.watcher = () => this.reload();
        fs.watchFile(this.pdf, { interval: 1000 }, this.watcher);
    }

    html(media) {
        const w = this.panel.webview;
        const uri = (f) => w.asWebviewUri(vscode.Uri.joinPath(media, f));
        const n = nonce();
        return `<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src ${w.cspSource} data: blob:; style-src ${w.cspSource} 'unsafe-inline'; font-src ${w.cspSource} data: blob:; script-src 'nonce-${n}'; connect-src ${w.cspSource}; worker-src blob:;">
<link rel="stylesheet" href="${uri('preview.css')}">
</head><body>
<div id="pages"></div>
<div id="msg"></div>
<script nonce="${n}">window.PDFJS_WORKER = "${uri('pdfjs/pdf.worker.min.js')}";</script>
<script nonce="${n}" src="${uri('pdfjs/pdf.min.js')}"></script>
<script nonce="${n}" src="${uri('preview.js')}"></script>
</body></html>`;
    }

    readMap() {
        this.map = [];
        try {
            if (fs.statSync(mapPath(this.pdf)).mtimeMs + 60000 < fs.statSync(this.pdf).mtimeMs) {
                return;  // stale map (pdf made by an older clatex)
            }
            for (const l of fs.readFileSync(mapPath(this.pdf), 'utf-8').split('\n')) {
                const [p, n] = l.trim().split(/\s+/).map(Number);
                if (p > 0 && n > 0) {
                    this.map.push([p, n]);
                }
            }
            this.map.sort((a, b) => a[0] - b[0]);
        } catch (e) {
            // no map: no sync
        }
    }

    // reload the pdf if it changed (force: always)
    reload(force) {
        let st;
        try {
            st = fs.statSync(this.pdf);
        } catch (e) {
            return;
        }
        if (!this.ready || (!force && st.mtimeMs === this.mtime)) {
            return;
        }
        this.mtime = st.mtimeMs;
        let data;
        try {
            data = fs.readFileSync(this.pdf);
        } catch (e) {
            return;
        }
        this.readMap();
        const page = this.pageForEditor() || this.page;
        this.panel.webview.postMessage({ type: 'load', data: new Uint8Array(data.buffer, data.byteOffset, data.byteLength), page });
    }

    // page of the frame containing the given .sl line (1-based)
    pageForLine(line) {
        let best = null;
        for (const [, l] of this.map) {
            if (l <= line && (best === null || l > best)) {
                best = l;
            }
        }
        if (best === null) {
            return this.map.length ? 1 : null;
        }
        const pages = this.map.filter(([, l]) => l === best).map(([p]) => p);
        // several pages from one line (@for, overlays): stay if we are on one of them
        return pages.includes(this.page) ? this.page : pages[0];
    }

    lineForPage(page) {
        const e = this.map.find(([p]) => p === page);
        return e ? e[1] : null;
    }

    editor() {
        return vscode.window.visibleTextEditors.find((e) => e.document.uri.fsPath === this.slFile);
    }

    pageForEditor() {
        const ed = this.editor();
        return ed && cfg().get('previewSync', true) ? this.pageForLine(ed.selection.active.line + 1) : null;
    }

    syncFromEditor(line) {
        if (!this.ready || !cfg().get('previewSync', true)) {
            return;
        }
        const page = this.pageForLine(line);
        if (page && page !== this.page) {
            this.page = page;
            this.panel.webview.postMessage({ type: 'goto', page });
        }
    }

    async onMessage(m) {
        if (m.type === 'ready') {
            this.ready = true;
            this.reload(true);
        } else if (m.type === 'page') {
            // page changed by scrolling in the preview: scroll the editor (not the cursor)
            this.page = m.page;
            const line = this.lineForPage(m.page);
            const ed = this.editor();
            if (m.user && line && ed && cfg().get('previewSync', true)) {
                const r = new vscode.Range(line - 1, 0, line - 1, 0);
                ed.revealRange(r, vscode.TextEditorRevealType.AtTop);
            }
        } else if (m.type === 'reveal') {
            // double click on a page: move the cursor to its frame
            const line = this.lineForPage(m.page);
            if (!line) {
                return;
            }
            this.page = m.page;
            const doc = await vscode.workspace.openTextDocument(this.slFile);
            const ed = this.editor();
            const sel = new vscode.Selection(line - 1, 0, line - 1, 0);
            await vscode.window.showTextDocument(doc, { viewColumn: ed ? ed.viewColumn : vscode.ViewColumn.One, selection: sel });
            const ed2 = this.editor();
            if (ed2) {
                ed2.revealRange(sel, vscode.TextEditorRevealType.InCenterIfOutsideViewport);
            }
        }
    }

    dispose() {
        fs.unwatchFile(this.pdf, this.watcher);
        previews.delete(this.pdf);
    }
}

// Open (or reveal) the preview of a .sl file
function show(slFile, focus) {
    const pdf = pdfPath(slFile);
    if (!fs.existsSync(pdf)) {
        return false;
    }
    let p = previews.get(pdf);
    if (p) {
        if (focus) {
            p.panel.reveal(undefined, true);
        }
        p.reload(false);
        return true;
    }
    p = new Preview(slFile, vscode.ViewColumn.Beside);
    previews.set(pdf, p);
    return true;
}

function isOpen(slFile) {
    return previews.has(pdfPath(slFile));
}

// After a compilation
function refresh(slFile) {
    const p = previews.get(pdfPath(slFile));
    if (p) {
        p.reload(false);
    }
}

function activate(context) {
    extUri = context.extensionUri;
    context.subscriptions.push(
        vscode.window.onDidChangeTextEditorSelection((e) => {
            const doc = e.textEditor.document;
            if (doc.languageId !== 'clatex-sl') {
                return;
            }
            const p = previews.get(pdfPath(doc.uri.fsPath));
            if (p) {
                p.syncFromEditor(e.selections[0].active.line + 1);
            }
        }),
        { dispose: () => [...previews.values()].forEach((p) => p.panel.dispose()) },
    );
}

module.exports = { activate, show, isOpen, refresh };
