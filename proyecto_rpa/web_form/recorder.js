// Grabador de procedimientos. Lo usan el panel de la web y recorder.py.
//
// Los pasos salen de lo que hace el usuario. El esquema de datos se deduce de los
// campos del formulario, así que sirve para cualquier página con un <form data-id>.
window.recorder = (() => {
    const ACCIONES = ['click', 'input'];
    let pasos = [];
    let grabando = false;

    const selector = el => el.id ? '#' + CSS.escape(el.id)
        : el.name ? `[name="${el.name}"]` : el.tagName.toLowerCase();
    const destino = el => ({ by: 'css', value: selector(el) });

    function anotar(e) {
        const el = e.type === 'click' ? e.target.closest('button, input[type="submit"]') : e.target;
        // Los botones del propio grabador no son parte del procedimiento
        if (!el || el.closest('.recorder-card')) return;
        if (e.type === 'click') {
            pasos.push({ type: 'click', target: destino(el) });
        } else {
            const type = el.tagName === 'SELECT' ? 'select' : 'type';
            const campo = el.name || el.id;
            // Si se corrige un campo, solo cuenta la última vez
            pasos = pasos.filter(p => !(p.type === type && p.target.value === selector(el)));
            pasos.push({ type, target: destino(el), value: campo ? `{{${campo}}}` : el.value });
        }
        pintar();
    }

    function parametro(el) {
        const p = { type: 'string', description: el.labels?.[0]?.textContent.trim() ?? '', required: el.required };
        if (el.tagName === 'SELECT') {
            p.type = 'enum';
            p.values = [...el.options].map(o => o.value).filter(Boolean);
        } else if (el.type === 'number') {
            p.type = el.step === '1' ? 'integer' : 'float';
            if (el.min !== '') p.min = Number(el.min);
        }
        return p;
    }

    function workflow() {
        const form = document.querySelector('form[data-id]');
        if (!form) throw new Error('La página no tiene un <form data-id>');
        const { id, titulo, descripcion, tags, confirma } = form.dataset;
        const campos = [...form.elements].filter(el => el.name);
        return {
            id, titulo, descripcion,
            app: 'WebForm Local',
            url: location.href,
            tags: tags.split(',').map(t => t.trim()),
            param_schema: Object.fromEntries(campos.map(el => [el.name, parametro(el)])),
            steps: [...pasos, { type: 'wait_for_text', target: { by: 'css', value: '#toast' }, contains: confirma }],
        };
    }

    function pintar() {
        if (!document.getElementById('btn_start')) return;
        document.getElementById('btn_start').disabled = grabando;
        document.getElementById('btn_stop').disabled = !grabando;
        document.getElementById('btn_download').disabled = grabando || !pasos.length;
        document.getElementById('step_count').textContent =
            (grabando ? '● Grabando: ' : '') + pasos.length + ' pasos';
    }

    return {
        workflow,
        start() {
            pasos = [];
            grabando = true;
            ACCIONES.forEach(a => document.addEventListener(a, anotar, true));
            pintar();
        },
        stop() {
            grabando = false;
            ACCIONES.forEach(a => document.removeEventListener(a, anotar, true));
            pintar();
        },
        download() {
            const wf = workflow();
            const a = document.createElement('a');
            a.href = URL.createObjectURL(new Blob([JSON.stringify(wf, null, 4)], { type: 'application/json' }));
            a.download = wf.id + '.workflow.json';
            a.click();
            URL.revokeObjectURL(a.href);
        },
    };
})();
