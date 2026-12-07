document.addEventListener('DOMContentLoaded', function () {
  const numero = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 0 });
  const dinero = (valor) => '$ ' + numero.format(valor || 0);

  /* ---------- Orden rápida: autocompletar por cédula ---------- */
  const cedula = document.getElementById('id_cedula');
  const nombre = document.getElementById('id_nombre');
  if (cedula && nombre) {
    cedula.addEventListener('blur', async function () {
      if (this.value.trim().length < 5) return;
      try {
        const res = await fetch(`/pacientes/buscar/?q=${encodeURIComponent(this.value)}`);
        const data = await res.json();
        if (data.results && data.results.length) {
          const p = data.results[0];
          nombre.value = p.nombre;
          const apellido = document.getElementById('id_apellido');
          const celular = document.getElementById('id_celular');
          if (celular && p.celular) celular.value = p.celular;
          const aviso = document.getElementById('aviso-paciente');
          if (aviso) {
            aviso.className = 'alert alert-success py-2 small';
            aviso.textContent = `Paciente encontrado: ${p.nombre} · ${p.cedula}`;
          }
        }
      } catch (e) { /* silencioso */ }
    });
  }

  /* ---------- Ventas: cálculo en vivo de facturado / pagado / pendiente ---------- */
  const formVenta = document.getElementById('venta-form');
  if (!formVenta) return;

  const campoConsulta = document.getElementById('id_consulta_monto');
  const campoVenta = document.getElementById('id_total_venta');
  const resumen = {
    consulta: document.getElementById('resumen-consulta'),
    venta: document.getElementById('resumen-venta'),
    facturado: document.getElementById('resumen-facturado'),
    pagado: document.getElementById('resumen-pagado'),
    sobrante: document.getElementById('resumen-sobrante'),
    filaSobrante: document.getElementById('fila-sobrante'),
    pendiente: document.getElementById('resumen-pendiente'),
    badge: document.getElementById('badge-pendiente'),
    barra: document.getElementById('barra-pago'),
  };

  function recalcular() {
    // Abono (consulta) + Valor Venta = total a cobrar.
    const abono = parseFloat(campoConsulta && campoConsulta.value) || 0;
    const venta = parseFloat(campoVenta && campoVenta.value) || 0;
    const total = abono + venta;
    let pagado = 0;

    formVenta.querySelectorAll('input[name^="pagos-"][name$="-monto"]').forEach((input) => {
      const fila = input.closest('tr');
      const borrar = fila && fila.querySelector('input[name$="-DELETE"]');
      if (borrar && borrar.checked) return;
      pagado += parseFloat(input.value) || 0;
    });

    const pendiente = Math.max(total - pagado, 0);
    const sobrante = Math.max(pagado - total, 0);
    if (resumen.consulta) resumen.consulta.textContent = dinero(abono);
    if (resumen.venta) resumen.venta.textContent = dinero(venta);
    if (resumen.facturado) resumen.facturado.textContent = dinero(total);
    if (resumen.pagado) resumen.pagado.textContent = dinero(pagado);
    if (resumen.sobrante) resumen.sobrante.textContent = dinero(sobrante);
    if (resumen.filaSobrante) resumen.filaSobrante.classList.toggle('d-none', sobrante <= 0);
    if (resumen.pendiente) resumen.pendiente.textContent = dinero(pendiente);
    if (resumen.badge) {
      if (pendiente > 0) {
        resumen.badge.className = 'alert alert-warning py-2 px-3 small mt-3 mb-0 text-center';
        resumen.badge.innerHTML = `<i class="bi bi-exclamation-circle me-1"></i>Pendiente: ${dinero(pendiente)}`;
      } else if (sobrante > 0) {
        resumen.badge.className = 'alert alert-danger py-2 px-3 small mt-3 mb-0 text-center';
        resumen.badge.innerHTML = `<i class="bi bi-exclamation-triangle me-1"></i>Sobrante: ${dinero(sobrante)}`;
      } else {
        resumen.badge.className = 'alert alert-success py-2 px-3 small mt-3 mb-0 text-center';
        resumen.badge.innerHTML = '<i class="bi bi-check-circle me-1"></i>Abono + Venta concordado';
      }
    }
    if (resumen.barra) {
      const porcentaje = total > 0 ? Math.min((pagado / total) * 100, 100) : 0;
      resumen.barra.style.width = porcentaje + '%';
      resumen.barra.className = 'progress-bar ' + (pendiente > 0 ? 'bg-warning' : sobrante > 0 ? 'bg-danger' : 'bg-success');
    }
  }

  formVenta.addEventListener('input', (e) => {
    if (e.target.matches('#id_consulta_monto, #id_total_venta, input[name^="pagos-"][name$="-monto"]')) recalcular();
  });
  formVenta.addEventListener('change', (e) => {
    if (e.target.matches('input[name^="pagos-"][name$="-DELETE"]')) {
      const fila = e.target.closest('tr');
      if (fila) fila.classList.toggle('opacity-50', e.target.checked);
      recalcular();
    }
  });
  recalcular();

  /* ---------- Filas dinámicas de formas de pago ---------- */
  const btnAgregarPago = document.getElementById('btn-agregar-pago');
  const cuerpoPagos = document.getElementById('pagos-body');
  const plantillaPago = document.getElementById('pago-empty-template');
  const totalPagos = document.getElementById('id_pagos-TOTAL_FORMS');

  if (btnAgregarPago && cuerpoPagos && plantillaPago && totalPagos) {
    btnAgregarPago.addEventListener('click', () => {
      const indice = parseInt(totalPagos.value, 10) || 0;
      const html = plantillaPago.innerHTML.replace(/__prefix__/g, indice);
      cuerpoPagos.insertAdjacentHTML('beforeend', html);
      totalPagos.value = String(indice + 1);
      recalcular();
    });
  }

  /* ---------- Cliente: modal con F7 y creación rápida ---------- */
  const btnBuscar = document.getElementById('btn-buscar-cliente');
  if (!btnBuscar || typeof bootstrap === 'undefined') return;

  const modalEl = document.getElementById('modal-cliente');
  const modal = new bootstrap.Modal(modalEl);
  const campoPaciente = document.getElementById('id_paciente');
  const campoCedula = document.getElementById('id_cliente_cedula');
  const campoNombre = document.getElementById('id_cliente_nombre');
  const campoApellido = document.getElementById('id_cliente_apellido');
  const campoCelular = document.getElementById('id_cliente_celular');
  const cajaCliente = document.getElementById('cliente-seleccionado');
  const textoCliente = document.getElementById('cliente-seleccionado-texto');
  const buscador = document.getElementById('buscar-cliente');
  const resultados = document.getElementById('resultados-clientes');
  const mensajeModal = document.getElementById('mensaje-modal');

  function seleccionarCliente(cliente) {
    campoPaciente.value = cliente.id;
    campoCedula.value = cliente.cedula || '';
    const partes = (cliente.nombre || '').trim().split(/\s+/);
    campoNombre.value = partes.shift() || '';
    campoApellido.value = partes.join(' ');
    campoCelular.value = cliente.celular || '';
    textoCliente.textContent = `Cliente registrado: ${cliente.nombre} · ${cliente.cedula}`;
    cajaCliente.classList.remove('d-none');
    modal.hide();
  }

  function limpiarSeleccion() {
    campoPaciente.value = '';
    cajaCliente.classList.add('d-none');
  }

  campoCedula.addEventListener('input', limpiarSeleccion);
  campoNombre.addEventListener('input', limpiarSeleccion);
  document.getElementById('btn-limpiar-cliente').addEventListener('click', limpiarSeleccion);

  btnBuscar.addEventListener('click', () => {
    buscador.value = '';
    resultados.innerHTML = '<div class="text-muted small p-3">Escribe al menos 2 caracteres para buscar.</div>';
    modal.show();
    buscador.focus();
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'F7') {
      e.preventDefault();
      if (!modalEl.classList.contains('show')) btnBuscar.click();
    }
  });

  let temporizadorBusqueda;
  buscador.addEventListener('input', function () {
    clearTimeout(temporizadorBusqueda);
    const q = this.value.trim();
    if (q.length < 2) {
      resultados.innerHTML = '<div class="text-muted small p-3">Escribe al menos 2 caracteres para buscar.</div>';
      return;
    }
    temporizadorBusqueda = setTimeout(async () => {
      resultados.innerHTML = '<div class="text-muted small p-3">Buscando…</div>';
      try {
        const res = await fetch(`/pacientes/buscar/?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        if (!data.results.length) {
          resultados.innerHTML = '<div class="text-muted small p-3">No hay pacientes con ese dato. Puedes crearlo abajo.</div>';
          return;
        }
        resultados.innerHTML = data.results.map((p, i) => `
          <button type="button" class="list-group-item list-group-item-action" data-indice="${i}">
            <div class="d-flex justify-content-between">
              <strong>${p.nombre}</strong>
              <span class="badge bg-light text-dark">${p.cedula}</span>
            </div>
            <div class="small text-muted">${p.celular || 'Sin celular'}</div>
          </button>`).join('');
        resultados.querySelectorAll('[data-indice]').forEach((boton) => {
          boton.addEventListener('click', () => seleccionarCliente(data.results[Number(boton.dataset.indice)]));
        });
      } catch (error) {
        resultados.innerHTML = '<div class="text-danger small p-3">No se pudo realizar la búsqueda.</div>';
      }
    }, 250);
  });

  document.getElementById('form-cliente-rapido').addEventListener('submit', async function (e) {
    e.preventDefault();
    const datos = new URLSearchParams({
      cedula: document.getElementById('modal-cedula').value.trim(),
      nombre: document.getElementById('modal-nombre').value.trim(),
      apellido: document.getElementById('modal-apellido').value.trim(),
      celular: document.getElementById('modal-celular').value.trim(),
    });
    try {
      const res = await fetch('/pacientes/crear-rapido/', {
        method: 'POST',
        headers: {
          'X-CSRFToken': window.VENTAS_CSRF || '',
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: datos.toString(),
      });
      const data = await res.json();
      if (!res.ok) {
        mensajeModal.textContent = data.error || 'No se pudo crear el cliente.';
        mensajeModal.classList.remove('d-none');
        return;
      }
      mensajeModal.classList.add('d-none');
      this.reset();
      seleccionarCliente(data);
    } catch (error) {
      mensajeModal.textContent = 'No se pudo conectar con el servidor.';
      mensajeModal.classList.remove('d-none');
    }
  });
});
