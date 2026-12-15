// Lógica común de las tres páginas: enviar el formulario y pintar los productos.
const $ = id => document.getElementById(id);
const formulario = document.querySelector('form[data-id]');
const euros = new Intl.NumberFormat('es-ES', { style: 'currency', currency: 'EUR' });

let ocultar;
function avisar(texto) {
    $('toast').textContent = '✓ ' + texto;
    $('toast').hidden = false;
    clearTimeout(ocultar);
    ocultar = setTimeout(() => { $('toast').hidden = true; }, 3000);
}

async function pintarProductos() {
    const productos = await (await fetch('/api/productos')).json();
    $('sin_productos').hidden = productos.length > 0;
    $('productos').replaceChildren(...productos.map(p => {
        const fila = document.createElement('tr');
        for (const [valor, num] of [[p.nombre], [p.categoria], [euros.format(p.precio), 1], [p.stock, 1]]) {
            const celda = fila.insertCell();
            celda.textContent = valor;
            if (num) celda.className = 'num';
        }
        return fila;
    }));
}

formulario.addEventListener('submit', async e => {
    e.preventDefault();
    $('error').hidden = true;
    $('toast').hidden = true;
    const respuesta = await fetch(formulario.getAttribute('action'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(formulario))),
    });
    const datos = await respuesta.json();
    if (respuesta.ok) {
        formulario.reset();
        avisar(datos.mensaje);
        pintarProductos();
    } else {
        $('error').textContent = datos.mensaje;
        $('error').hidden = false;
    }
});

pintarProductos();
