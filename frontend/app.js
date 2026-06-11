/* App d'autoria de preguntes — frontend vanilla JS */

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

let TEMES = {};            // estructura de parts i temes (del backend)
let estatLlista = { pagina: 1, perPagina: 50, total: 0 };
let preguntaEditada = null; // id de la pregunta en edició (null = nova)
let grupOriginal = null;    // {part, tema, any} de la pregunta en edició

// ---------------------------------------------------------------- utilitats

async function api(ruta, opcions = {}) {
  const resposta = await fetch(ruta, {
    headers: { "Content-Type": "application/json" },
    ...opcions,
  });
  const dades = await resposta.json().catch(() => null);
  if (!resposta.ok) {
    const detall = dades && dades.detail;
    throw { errors: Array.isArray(detall) ? detall : [detall || "Error inesperat."] };
  }
  return dades;
}

function debounce(fn, ms) {
  let temporitzador;
  return (...args) => {
    clearTimeout(temporitzador);
    temporitzador = setTimeout(() => fn(...args), ms);
  };
}

// Escapa també les cometes: el resultat s'insereix dins d'atributs HTML
function escapaHtml(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

const NOMS_PART = {
  comuna: "Comuna",
  especifica_general: "Específica gen.",
  examen_real: "Examen real",
};

// ---------------------------------------------------------------- navegació

function mostraVista(nom) {
  $$(".vista").forEach((v) => v.classList.add("oculta"));
  $(`#vista-${nom}`).classList.remove("oculta");
  $$("nav button").forEach((b) =>
    b.classList.toggle("actiu", b.dataset.vista === nom));

  if (nom === "llista") carregaLlista();
  if (nom === "progres") carregaProgres();
}

$$("nav button").forEach((b) => {
  b.addEventListener("click", () => {
    if (b.id === "btn-nova") obreFormulariNou();
    else mostraVista(b.dataset.vista);
  });
});

// ---------------------------------------------------------------- temes

async function carregaTemes() {
  TEMES = await api("/api/temes");
  omplePartTema($("#f-part").value, $("#f-tema"), true);
}

function omplePartTema(part, selector, ambBuit) {
  const temes = (TEMES[part] && TEMES[part].temes) || {};
  selector.innerHTML = ambBuit ? '<option value="">Tots els temes</option>' : "";
  for (const [num, titol] of Object.entries(temes)) {
    const opcio = document.createElement("option");
    opcio.value = num;
    opcio.textContent = `${num} — ${titol}`;
    selector.appendChild(opcio);
  }
}

// ---------------------------------------------------------------- vista llista

async function carregaLlista() {
  const parametres = new URLSearchParams({
    pagina: estatLlista.pagina,
    per_pagina: estatLlista.perPagina,
  });
  const filtres = {
    part: $("#f-part").value,
    tema: $("#f-tema").value,
    dificultat: $("#f-dificultat").value,
    revisada: $("#f-revisada").value,
    activa: $("#f-activa").value,
    origen: $("#f-origen").value,
    cerca: $("#f-cerca").value.trim(),
  };
  for (const [clau, valor] of Object.entries(filtres)) {
    if (valor) parametres.set(clau, valor);
  }

  const dades = await api(`/api/preguntes?${parametres}`);
  estatLlista.total = dades.total;

  const cos = $("#taula-preguntes tbody");
  cos.innerHTML = "";
  for (const p of dades.resultats) {
    const fila = document.createElement("tr");
    if (!p.activa) fila.classList.add("inactiva");
    fila.innerHTML = `
      <td>${escapaHtml(p.id)}</td>
      <td>${NOMS_PART[p.part] || p.part}</td>
      <td>${p.part === "examen_real" ? (p.any ?? "—") : (p.tema ?? "—")}</td>
      <td>${p.dificultat === "facil" ? "Fàcil" : "Normal"}</td>
      <td>${p.origen === "academia" ? "Acadèmia" : "Propi"}</td>
      <td class="enunciat-cela">${escapaHtml(p.enunciat)}</td>
      <td class="cela-revisada ${p.revisada ? "ok" : "ko"}"
          title="Clica per canviar l'estat de revisió">${p.revisada ? "✓" : "✗"}</td>
      <td>${p.activa ? "Sí" : "No"}</td>`;
    fila.addEventListener("click", () => obreFormulariEdicio(p.id));
    fila.querySelector(".cela-revisada").addEventListener("click", async (event) => {
      event.stopPropagation();
      const resposta = await api(`/api/preguntes/${encodeURIComponent(p.id)}/revisada`, {
        method: "POST",
        body: JSON.stringify({ revisada: !p.revisada }),
      });
      p.revisada = resposta.revisada;
      const cela = event.currentTarget;
      cela.textContent = p.revisada ? "✓" : "✗";
      cela.classList.toggle("ok", p.revisada);
      cela.classList.toggle("ko", !p.revisada);
    });
    cos.appendChild(fila);
  }

  const totalPagines = Math.max(1, Math.ceil(dades.total / estatLlista.perPagina));
  $("#pag-info").textContent = `Pàgina ${estatLlista.pagina} de ${totalPagines}`;
  $("#pag-anterior").disabled = estatLlista.pagina <= 1;
  $("#pag-seguent").disabled = estatLlista.pagina >= totalPagines;
  $("#resum-llista").textContent = `${dades.total} preguntes trobades`;
}

function reiniciaLlista() {
  estatLlista.pagina = 1;
  carregaLlista();
}

$("#f-part").addEventListener("change", () => {
  omplePartTema($("#f-part").value, $("#f-tema"), true);
  reiniciaLlista();
});
["#f-tema", "#f-dificultat", "#f-revisada", "#f-activa", "#f-origen"].forEach((sel) =>
  $(sel).addEventListener("change", reiniciaLlista));
$("#f-cerca").addEventListener("input", debounce(reiniciaLlista, 350));

$("#pag-anterior").addEventListener("click", () => {
  estatLlista.pagina--; carregaLlista();
});
$("#pag-seguent").addEventListener("click", () => {
  estatLlista.pagina++; carregaLlista();
});

// ---------------------------------------------------------------- formulari

function actualitzaCampsPart() {
  const part = $("#p-part").value;
  const esExamen = part === "examen_real";
  $("#grup-tema").classList.toggle("oculta", esExamen);
  $("#grup-any").classList.toggle("oculta", !esExamen);
  if (!esExamen) omplePartTema(part, $("#p-tema"), false);
}

// En edició, avisa que l'id es regenerarà si es canvia de part/tema/any.
function comprovaReassignacio() {
  const avis = $("#avis-reassignacio");
  if (!preguntaEditada || !grupOriginal) {
    avis.classList.add("oculta");
    return;
  }
  const part = $("#p-part").value;
  const tema = part === "examen_real" ? null : parseInt($("#p-tema").value, 10) || null;
  const anyV = part === "examen_real" ? parseInt($("#p-any").value, 10) || null : null;
  const canvia = part !== grupOriginal.part || tema !== grupOriginal.tema || anyV !== grupOriginal.any;
  avis.classList.toggle("oculta", !canvia);
  if (canvia) {
    avis.textContent = `ℹ Has reassignat la part/tema/any. L'id (${preguntaEditada}) és immutable i es manté, encara que ja no coincideixi amb la nova ubicació.`;
  }
}

$("#p-part").addEventListener("change", () => { actualitzaCampsPart(); comprovaReassignacio(); });
["#p-tema", "#p-any"].forEach((sel) =>
  $(sel).addEventListener("change", comprovaReassignacio));

function buidaFormulari() {
  $("#formulari").reset();
  $("#p-id").value = "";
  $("#p-activa").checked = true;
  $("#form-errors").classList.add("oculta");
  $("#avis-duplicats").classList.add("oculta");
  $("#avis-reassignacio").classList.add("oculta");
  actualitzaCampsPart();
}

function obreFormulariNou() {
  preguntaEditada = null;
  grupOriginal = null;
  buidaFormulari();
  $("#form-titol").textContent = "Nova pregunta";
  $("#p-part").disabled = false;
  $("#p-tema").disabled = false;
  $("#p-any").disabled = false;
  $("#btn-elimina").classList.add("oculta");
  mostraVista("formulari");
}

async function obreFormulariEdicio(id) {
  const p = await api(`/api/preguntes/${encodeURIComponent(id)}`);
  preguntaEditada = p.id;
  grupOriginal = { part: p.part, tema: p.tema ?? null, any: p.any ?? null };
  buidaFormulari();
  $("#form-titol").textContent = `Edita ${p.id}`;
  $("#p-id").value = p.id;
  $("#p-part").value = p.part;
  actualitzaCampsPart();
  if (p.part === "examen_real") $("#p-any").value = p.any ?? "";
  else $("#p-tema").value = p.tema ?? "";
  // Part, tema i any es poden reassignar; si canvien, l'id es regenera en desar.
  $("#p-part").disabled = false;
  $("#p-tema").disabled = false;
  $("#p-any").disabled = false;

  $("#p-enunciat").value = p.enunciat;
  $("#p-opcio-a").value = p.opcio_a;
  $("#p-opcio-b").value = p.opcio_b;
  $("#p-opcio-c").value = p.opcio_c;
  $("#p-opcio-d").value = p.opcio_d;
  const radio = document.querySelector(`input[name="correcta"][value="${p.correcta}"]`);
  if (radio) radio.checked = true;
  $("#p-explicacio").value = p.explicacio;
  $("#p-dificultat").value = p.dificultat;
  $("#p-origen").value = p.origen || "propi";
  $("#p-font").value = p.font || "";
  $("#p-referencia").value = p.referencia_legal || "";
  $("#p-revisada").checked = p.revisada;
  $("#p-activa").checked = p.activa;

  $("#btn-elimina").classList.remove("oculta");
  mostraVista("formulari");
}

function dadesDelFormulari() {
  const part = $("#p-part").value;
  const correcta = document.querySelector('input[name="correcta"]:checked');
  return {
    part,
    tema: part === "examen_real" ? null : parseInt($("#p-tema").value, 10) || null,
    any: part === "examen_real" ? parseInt($("#p-any").value, 10) || null : null,
    enunciat: $("#p-enunciat").value,
    opcio_a: $("#p-opcio-a").value,
    opcio_b: $("#p-opcio-b").value,
    opcio_c: $("#p-opcio-c").value,
    opcio_d: $("#p-opcio-d").value,
    correcta: correcta ? correcta.value : "",
    explicacio: $("#p-explicacio").value,
    dificultat: $("#p-dificultat").value,
    origen: $("#p-origen").value,
    font: $("#p-font").value,
    referencia_legal: $("#p-referencia").value,
    revisada: $("#p-revisada").checked,
    activa: $("#p-activa").checked,
  };
}

function mostraErrors(errors) {
  const caixa = $("#form-errors");
  caixa.innerHTML = "<strong>Cal corregir:</strong><ul>" +
    errors.map((e) => `<li>${escapaHtml(e)}</li>`).join("") + "</ul>";
  caixa.classList.remove("oculta");
  caixa.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function desaPregunta() {
  const dades = dadesDelFormulari();
  if (preguntaEditada) {
    return api(`/api/preguntes/${encodeURIComponent(preguntaEditada)}`, {
      method: "PUT",
      body: JSON.stringify(dades),
    });
  }
  return api("/api/preguntes", { method: "POST", body: JSON.stringify(dades) });
}

$("#formulari").addEventListener("submit", async (esdeveniment) => {
  esdeveniment.preventDefault();
  try {
    await desaPregunta();
    mostraVista("llista");
  } catch (err) {
    mostraErrors(err.errors || ["Error en desar."]);
  }
});

$("#btn-desa-seguent").addEventListener("click", async () => {
  try {
    const desada = await desaPregunta();
    // conserva part/tema/any/dificultat/font per encadenar preguntes ràpid
    const part = $("#p-part").value;
    const tema = $("#p-tema").value;
    const anyValor = $("#p-any").value;
    const dificultat = $("#p-dificultat").value;
    const origen = $("#p-origen").value;
    const font = $("#p-font").value;
    obreFormulariNou();
    $("#p-part").value = part;
    actualitzaCampsPart();
    $("#p-tema").value = tema;
    $("#p-any").value = anyValor;
    $("#p-dificultat").value = dificultat;
    $("#p-origen").value = origen;
    $("#p-font").value = font;
    $("#form-titol").textContent = `Nova pregunta (anterior desada: ${desada.id})`;
  } catch (err) {
    mostraErrors(err.errors || ["Error en desar."]);
  }
});

$("#btn-elimina").addEventListener("click", async () => {
  if (!preguntaEditada) return;
  if (!confirm(`Segur que vols eliminar la pregunta ${preguntaEditada}?`)) return;
  await api(`/api/preguntes/${encodeURIComponent(preguntaEditada)}`, { method: "DELETE" });
  mostraVista("llista");
});

$("#btn-cancela").addEventListener("click", () => mostraVista("llista"));

// Dreceres de teclat al formulari: Ctrl+S = Desa, Ctrl+Retorn = Desa i crea següent
document.addEventListener("keydown", (event) => {
  if ($("#vista-formulari").classList.contains("oculta")) return;
  if (!(event.ctrlKey || event.metaKey)) return;
  if (event.key === "s") {
    event.preventDefault();
    $("#btn-desa").click();
  } else if (event.key === "Enter") {
    event.preventDefault();
    $("#btn-desa-seguent").click();
  }
});

// --- detecció de duplicats en temps real mentre s'escriu l'enunciat ---

const comprovaDuplicatsEnViu = debounce(async () => {
  const enunciat = $("#p-enunciat").value.trim();
  const caixa = $("#avis-duplicats");
  if (enunciat.length < 15) {
    caixa.classList.add("oculta");
    return;
  }
  try {
    const resposta = await api("/api/duplicats/comprova", {
      method: "POST",
      body: JSON.stringify({ enunciat, exclou_id: preguntaEditada }),
    });
    if (resposta.similars.length === 0) {
      caixa.classList.add("oculta");
      return;
    }
    caixa.innerHTML = "<strong>⚠ Possible duplicat!</strong> Preguntes semblants:<ul>" +
      resposta.similars.map((s) =>
        `<li><b>${escapaHtml(s.id)}</b> (similitud ${(s.similitud * 100).toFixed(0)}%): ` +
        `${escapaHtml(s.enunciat.slice(0, 160))}…</li>`).join("") + "</ul>";
    caixa.classList.remove("oculta");
  } catch {
    caixa.classList.add("oculta");
  }
}, 500);

$("#p-enunciat").addEventListener("input", comprovaDuplicatsEnViu);

// ---------------------------------------------------------------- duplicats (escaneig)

$("#btn-escaneja").addEventListener("click", async () => {
  const llindar = $("#dup-llindar").value || 0.85;
  const contenidor = $("#dup-resultat");
  contenidor.innerHTML = "<p>Escanejant tota la base de dades…</p>";
  try {
    const dades = await api(`/api/duplicats/escaneja?llindar=${llindar}`);
    if (dades.parells.length === 0) {
      contenidor.innerHTML = "<p class='resultat-ok'>Cap parell sospitós per sobre del llindar. ✓</p>";
      return;
    }
    contenidor.innerHTML = `<p>${dades.parells.length} parells sospitosos:</p>` +
      dades.parells.map((p) => `
        <div class="parell">
          <p><span class="similitud">${(p.similitud * 100).toFixed(1)}%</span> de similitud</p>
          <p><a data-id="${escapaHtml(p.id_a)}">${escapaHtml(p.id_a)}</a>: ${escapaHtml(p.enunciat_a)}</p>
          <p><a data-id="${escapaHtml(p.id_b)}">${escapaHtml(p.id_b)}</a>: ${escapaHtml(p.enunciat_b)}</p>
        </div>`).join("");
    contenidor.querySelectorAll("a[data-id]").forEach((enllac) =>
      enllac.addEventListener("click", () => obreFormulariEdicio(enllac.dataset.id)));
  } catch (err) {
    contenidor.innerHTML = `<p class='resultat-ko'>${escapaHtml((err.errors || ["Error"]).join(", "))}</p>`;
  }
});

// ---------------------------------------------------------------- progrés

async function carregaProgres() {
  const dades = await api("/api/progres");
  $("#progres-global").innerHTML =
    `<strong>Total del banc: ${dades.total_general} preguntes</strong> — ` +
    `${dades.total_revisades} revisades, ${dades.total_actives} actives.`;

  const contenidor = $("#progres-contingut");
  contenidor.innerHTML = "";
  for (const clauPart of ["comuna", "especifica_general", "examen_real"]) {
    const bloc = dades[clauPart];
    if (!bloc) continue;
    const div = document.createElement("div");
    div.className = "bloc-progres";
    div.innerHTML = `<h3>${escapaHtml(bloc.nom)} — ${bloc.total} preguntes</h3>`;

    for (const fila of bloc.temes) {
      const objectiu = fila.objectiu || 0;
      const percentatge = objectiu > 0 ? Math.min(100, (fila.total / objectiu) * 100) : 0;
      const filaDiv = document.createElement("div");
      filaDiv.className = "fila-progres";
      filaDiv.innerHTML = `
        <span><b>${clauPart === "examen_real" ? fila.tema : "T" + fila.tema}</b></span>
        <span title="${escapaHtml(fila.titol)}">${escapaHtml(fila.titol)}</span>
        <div class="barra"><div class="${percentatge >= 100 ? "completa" : ""}"
             style="width:${percentatge}%"></div></div>
        <span>${fila.total}${objectiu ? " / " + objectiu : ""}
              <small>(${fila.revisades} rev.)</small></span>
        <span>Objectiu: <input type="number" min="0" value="${objectiu}"
              data-part="${clauPart}" data-tema="${fila.tema}"></span>`;
      div.appendChild(filaDiv);
    }
    contenidor.appendChild(div);
  }

  contenidor.querySelectorAll("input[data-part]").forEach((entrada) => {
    entrada.addEventListener("change", async () => {
      await api("/api/objectius", {
        method: "PUT",
        body: JSON.stringify({
          part: entrada.dataset.part,
          tema: parseInt(entrada.dataset.tema, 10),
          objectiu: parseInt(entrada.value, 10) || 0,
        }),
      });
      carregaProgres();
    });
  });
}

// ---------------------------------------------------------------- importació

$("#btn-importa").addEventListener("click", async () => {
  const fitxer = $("#fitxer-import").files[0];
  const contenidor = $("#import-resultat");
  if (!fitxer) {
    contenidor.innerHTML = "<p class='resultat-ko'>Selecciona primer un fitxer JSON.</p>";
    return;
  }
  let contingut;
  try {
    contingut = JSON.parse(await fitxer.text());
  } catch {
    contenidor.innerHTML = "<p class='resultat-ko'>El fitxer no és JSON vàlid.</p>";
    return;
  }
  contenidor.innerHTML = "<p>Important…</p>";
  try {
    const resultat = await api("/api/importa", {
      method: "POST",
      body: JSON.stringify(contingut),
    });
    let html = `<p class="resultat-ok">${resultat.importades} preguntes importades.</p>`;
    if (resultat.rebutjades > 0) {
      html += `<p class="resultat-ko">${resultat.rebutjades} rebutjades:</p><ul>` +
        resultat.detall_rebutjades.map((r) =>
          `<li>Posició ${r.index}: ${escapaHtml(r.motius.join(" · "))}</li>`).join("") +
        "</ul>";
    }
    contenidor.innerHTML = html;
  } catch (err) {
    contenidor.innerHTML = `<p class='resultat-ko'>${escapaHtml((err.errors || ["Error"]).join(", "))}</p>`;
  }
});

// ---------------------------------------------------------------- exportació

function urlExportacio(format) {
  const parametres = new URLSearchParams();
  if ($("#e-part").value) parametres.set("part", $("#e-part").value);
  if ($("#e-tema").value) parametres.set("tema", $("#e-tema").value);
  if ($("#e-revisada").value) parametres.set("revisada", $("#e-revisada").value);
  if ($("#e-activa").value) parametres.set("activa", $("#e-activa").value);
  if ($("#e-origen").value) parametres.set("origen", $("#e-origen").value);
  const consulta = parametres.toString();
  return `/api/exporta/${format}${consulta ? "?" + consulta : ""}`;
}

$("#btn-exporta-json").addEventListener("click", () => {
  window.location.href = urlExportacio("json");
});
$("#btn-exporta-xlsx").addEventListener("click", () => {
  window.location.href = urlExportacio("xlsx");
});
$("#btn-exporta-produccio").addEventListener("click", () => {
  // Per defecte (sense filtre explícit) el backend ja agafa revisades + actives.
  const parametres = new URLSearchParams();
  if ($("#e-part").value) parametres.set("part", $("#e-part").value);
  if ($("#e-tema").value) parametres.set("tema", $("#e-tema").value);
  if ($("#e-origen").value) parametres.set("origen", $("#e-origen").value);
  if ($("#e-revisada").value) parametres.set("revisada", $("#e-revisada").value);
  if ($("#e-activa").value) parametres.set("activa", $("#e-activa").value);
  const consulta = parametres.toString();
  window.location.href = `/api/exporta/produccio${consulta ? "?" + consulta : ""}`;
});

// ---------------------------------------------------------------- inici

(async function inicia() {
  await carregaTemes();
  actualitzaCampsPart();
  carregaLlista();
})();
