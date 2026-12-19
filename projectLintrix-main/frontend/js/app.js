/* ============================================
   LINTRIX
   NAVIGATION + MATRIX CALCULATOR + SQLITE HISTORY
============================================ */

/* ============================================
1. NAVIGATION ELEMENTS
============================================ */

const introPage = document.getElementById("introPage");
const methodPage = document.getElementById("methodPage");
const calculatorPage = document.getElementById("calculatorPage");
const obeChoicePage = document.getElementById("obeChoicePage");
const equationPage = document.getElementById("equationPage");
const matrixOperationPage = document.getElementById("matrixOperationPage");
const singleMatrixPage = document.getElementById("singleMatrixPage");
const cramerPage = document.getElementById("cramerPage");
const historyPage = document.getElementById("historyPage");

const startButton = document.getElementById("startButton");
const brandHome = document.getElementById("brandHome");
const obeMethod = document.getElementById("obeMethod");
const obeMatrixChoice = document.getElementById("obeMatrixChoice");
const obeEquationChoice = document.getElementById("obeEquationChoice");

const backToIntro = document.getElementById("backToIntro");
const backToMethod = document.getElementById("backToMethod");
const backToMethodFromObe = document.getElementById("backToMethodFromObe");
const backToObeChoice = document.getElementById("backToObeChoice");

/* ============================================
2. CALCULATOR ELEMENTS (OBE)
============================================ */

const rowsInput = document.getElementById("rows");
const colsInput = document.getElementById("cols");
const matrixGrid = document.getElementById("matrixGrid");
const applySizeButton = document.getElementById("applySize");
const solveButton = document.getElementById("solveButton");
const clearButton = document.getElementById("clearButton");
const themeToggle = document.getElementById("themeToggle");

const emptyState = document.getElementById("emptyState");
const resultContent = document.getElementById("resultContent");
const resultMatrix = document.getElementById("resultMatrix");
const stepsList = document.getElementById("stepsList");
const errorMessage = document.getElementById("errorMessage");

// OBE PERSAMAAN
const equationCountInput = document.getElementById("equationCount");
const applyEquationCountButton = document.getElementById("applyEquationCount");
const equationInputs = document.getElementById("equationInputs");
const clearEquationsButton = document.getElementById("clearEquations");
const solveEquationsButton = document.getElementById("solveEquations");
const equationError = document.getElementById("equationError");
const equationEmptyState = document.getElementById("equationEmptyState");
const equationResultContent = document.getElementById("equationResultContent");
const equationInitialMatrix = document.getElementById("equationInitialMatrix");
const equationResultMatrix = document.getElementById("equationResultMatrix");
const equationSolution = document.getElementById("equationSolution");
const equationStepsList = document.getElementById("equationStepsList");

let currentEquationCount = 2;
let currentRows = 2;
let currentCols = 3;

/* ============================================
3. PAGE NAVIGATION
============================================ */

function showPage(page) {
  const pages = [introPage, methodPage, calculatorPage, obeChoicePage, equationPage, matrixOperationPage, singleMatrixPage, cramerPage, historyPage];

  pages.forEach((item) => {
    if (item) item.hidden = true;
  });

  page.hidden = false;

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
}

// Intro -> langsung ke kategori matriks
startButton.addEventListener("click", () => showPage(methodPage));
obeMethod.addEventListener("click", () => showPage(obeChoicePage));

obeMatrixChoice.addEventListener("click", () => {
  resetResult();
  hideError();
  showPage(calculatorPage);
});

obeEquationChoice.addEventListener("click", () => {
  resetEquationResult();
  hideEquationError();
  showPage(equationPage);
});

backToMethodFromObe.addEventListener("click", () => showPage(methodPage));
backToObeChoice.addEventListener("click", () => showPage(obeChoicePage));
backToIntro.addEventListener("click", () => showPage(introPage));
backToMethod.addEventListener("click", () => showPage(methodPage));

// Klik logo/nama Lintrix di navbar -> kembali ke beranda
brandHome.addEventListener("click", () => showPage(introPage));

/* ============================================
4. FORMAT ANGKA & PECAHAN EKSAK
============================================ */

function toExactFractionString(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return String(value);
  if (Math.abs(num) < 1e-10) return "0";
  if (Math.abs(num - Math.round(num)) < 1e-9) {
    return String(Math.round(num));
  }

  const sign = num < 0 ? -1 : 1;
  const x = Math.abs(num);
  const maxDenom = 10000;
  let h1 = 1,
    h2 = 0,
    k1 = 0,
    k2 = 1;
  let b = x;

  do {
    const a = Math.floor(b);
    let aux = h1;
    h1 = a * h1 + h2;
    h2 = aux;
    aux = k1;
    k1 = a * k1 + k2;
    k2 = aux;
    if (Math.abs(b - a) < 1e-12) break;
    b = 1 / (b - a);
  } while (Math.abs(x - h1 / k1) > 1e-9 && k1 <= maxDenom);

  if (k1 <= maxDenom && Math.abs(x - h1 / k1) < 1e-8) {
    if (k1 === 1) return String(sign * h1);
    return `${sign * h1}/${k1}`;
  }

  return Number(num.toPrecision(6)).toString();
}

function formatNumber(value) {
  return toExactFractionString(value);
}

/* ============================================
5. HELPER GRID & RENDER MATRIKS
============================================ */

function validateDimensions(rows, cols) {
  if (!Number.isSafeInteger(rows) || !Number.isSafeInteger(cols) || rows < 1 || cols < 1) {
    throw new Error("Baris dan kolom harus berupa bilangan bulat positif.");
  }
}

function createMatrix(rows, cols, previousMatrix = []) {
  validateDimensions(rows, cols);
  matrixGrid.replaceChildren();
  matrixGrid.style.setProperty("display", "grid", "important");
  matrixGrid.style.setProperty("grid-template-columns", `repeat(${cols}, 65px)`, "important");
  matrixGrid.style.width = "max-content";

  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < cols; j++) {
      const input = document.createElement("input");
      input.type = "number";
      input.step = "any";
      input.className = "matrix-input";
      input.placeholder = "0";
      input.setAttribute("aria-label", `Baris ${i + 1}, kolom ${j + 1}`);

      if (previousMatrix[i] && previousMatrix[i][j] !== undefined) {
        input.value = previousMatrix[i][j];
      } else {
        input.value = i === j ? 1 : 0;
      }
      matrixGrid.appendChild(input);
    }
  }

  currentRows = rows;
  currentCols = cols;
}

function getCurrentMatrixSafely() {
  const inputs = matrixGrid.querySelectorAll("input");
  const matrix = [];
  if (inputs.length !== currentRows * currentCols) return [];

  for (let i = 0; i < currentRows; i++) {
    const row = [];
    for (let j = 0; j < currentCols; j++) {
      row.push(inputs[i * currentCols + j].value);
    }
    matrix.push(row);
  }
  return matrix;
}

function changeMatrixSize() {
  const rows = Number(rowsInput.value);
  const cols = Number(colsInput.value);
  try {
    validateDimensions(rows, cols);
    const oldMatrix = getCurrentMatrixSafely();
    createMatrix(rows, cols, oldMatrix);
    resetResult();
    hideError();
  } catch (error) {
    showError(error.message);
  }
}

function getMatrix() {
  const inputs = matrixGrid.querySelectorAll("input");
  const matrix = [];
  if (inputs.length !== currentRows * currentCols) {
    throw new Error("Jumlah kotak input tidak sesuai dengan ukuran matriks.");
  }

  for (let i = 0; i < currentRows; i++) {
    const row = [];
    for (let j = 0; j < currentCols; j++) {
      const rawValue = inputs[i * currentCols + j].value.trim();
      if (rawValue === "") {
        throw new Error(`Elemen baris ${i + 1}, kolom ${j + 1} belum diisi.`);
      }
      const value = Number(rawValue);
      if (!Number.isFinite(value)) {
        throw new Error(`Elemen baris ${i + 1}, kolom ${j + 1} tidak valid.`);
      }
      row.push(value);
    }
    matrix.push(row);
  }
  return matrix;
}

function resetResult() {
  resultMatrix.replaceChildren();
  stepsList.replaceChildren();
  resultContent.hidden = true;
  emptyState.hidden = false;
}

function clearMatrix() {
  matrixGrid.querySelectorAll("input").forEach((input) => {
    input.value = "";
  });
  resetResult();
  hideError();
}

function displayResult(matrix) {
  resultMatrix.replaceChildren();
  matrix.forEach((row) => {
    const rowElement = document.createElement("div");
    rowElement.className = "result-row";
    row.forEach((value) => {
      const cell = document.createElement("span");
      cell.className = "result-cell";
      cell.style.minWidth = "54px";
      cell.textContent = formatNumber(value);
      rowElement.appendChild(cell);
    });
    resultMatrix.appendChild(rowElement);
  });
}

function createStepMatrix(matrix) {
  const wrapper = document.createElement("div");
  wrapper.className = "step-matrix";

  matrix.forEach((row) => {
    const rowElement = document.createElement("div");
    rowElement.className = "step-matrix-row";
    row.forEach((value) => {
      const cell = document.createElement("span");
      cell.className = "step-matrix-cell";
      cell.style.minWidth = "42px";
      cell.textContent = formatNumber(value);
      rowElement.appendChild(cell);
    });
    wrapper.appendChild(rowElement);
  });

  return wrapper;
}

/* ============================================
5B. VISUALISASI LANGKAH
   - "deret"  : deretan matriks dengan sorotan warna (pergantian kolom, pivot, kofaktor, dll.)
   - "sarrus" : diagram panah aturan Sarrus 3×3
   Data visual dikirim dari backend pada field `visual` di setiap langkah.
============================================ */

const SVG_NS = "http://www.w3.org/2000/svg";
let sarrusCounter = 0;

function tulisNama(target, nama) {
  // "A_x" -> A dengan subskrip x
  const bagian = String(nama).split("_");
  target.appendChild(document.createTextNode(bagian[0]));
  if (bagian.length > 1) {
    const sub = document.createElement("sub");
    sub.textContent = bagian.slice(1).join("_");
    target.appendChild(sub);
  }
}

function sorotCocok(sorot, baris, kolom) {
  const cocokBaris = sorot.baris === null || sorot.baris === undefined || sorot.baris === baris;
  const cocokKolom = sorot.kolom === null || sorot.kolom === undefined || sorot.kolom === kolom;
  return cocokBaris && cocokKolom;
}

function buatKotakMatriks(item) {
  const kotak = document.createElement("div");
  kotak.className = "vis-item";

  if (item.nama) {
    const nama = document.createElement("div");
    nama.className = "vis-nama";
    tulisNama(nama, item.nama);
    kotak.appendChild(nama);
  }

  const grid = document.createElement("div");
  grid.className = "vis-matriks";
  grid.style.gridTemplateColumns = `repeat(${item.matriks[0].length}, minmax(38px, auto))`;

  item.matriks.forEach((baris, r) => {
    baris.forEach((nilai, c) => {
      const sel = document.createElement("span");
      sel.className = "vis-sel";
      sel.textContent = formatNumber(nilai);
      (item.sorot || []).forEach((sorot) => {
        if (sorotCocok(sorot, r, c)) sel.classList.add(`vis-${sorot.gaya}`);
      });
      grid.appendChild(sel);
    });
  });
  kotak.appendChild(grid);

  if (item.keterangan) {
    const caption = document.createElement("div");
    caption.className = "vis-caption";
    caption.textContent = item.keterangan;
    kotak.appendChild(caption);
  }
  return kotak;
}

function buatLegenda(daftar) {
  const legenda = document.createElement("div");
  legenda.className = "vis-legenda";
  daftar.forEach((entri) => {
    const chip = document.createElement("span");
    chip.className = `vis-chip vis-${entri.gaya}`;
    chip.textContent = entri.teks;
    legenda.appendChild(chip);
  });
  return legenda;
}

function buatDeret(visual) {
  const wrap = document.createElement("div");
  wrap.className = "vis-wrap";

  const deret = document.createElement("div");
  deret.className = "vis-deret";
  (visual.item || []).forEach((item) => {
    if (item.operator !== undefined) {
      const op = document.createElement("span");
      op.className = String(item.operator).length > 2 ? "vis-operator vis-operator-kata" : "vis-operator";
      op.textContent = item.operator;
      deret.appendChild(op);
    } else if (Array.isArray(item.matriks) && item.matriks.length) {
      deret.appendChild(buatKotakMatriks(item));
    }
  });
  wrap.appendChild(deret);

  if (Array.isArray(visual.legenda) && visual.legenda.length) {
    wrap.appendChild(buatLegenda(visual.legenda));
  }
  if (visual.catatan) {
    const catatan = document.createElement("p");
    catatan.className = "vis-catatan";
    catatan.textContent = visual.catatan;
    wrap.appendChild(catatan);
  }
  return wrap;
}

function buatSarrus(visual) {
  const m = visual.matriks;
  const cw = 74;
  const ch = 58;
  const kiri = 34;
  const atas = 46;
  const bawah = 46;
  const kanan = 14;
  const lebar = kiri + cw * 5 + kanan;
  const tinggi = atas + ch * 3 + bawah;
  const id = ++sarrusCounter;

  const buat = (nama, atribut = {}, teks = null) => {
    const el = document.createElementNS(SVG_NS, nama);
    Object.entries(atribut).forEach(([k, v]) => el.setAttribute(k, v));
    if (teks !== null) el.textContent = teks;
    return el;
  };

  const svg = buat("svg", {
    viewBox: `0 0 ${lebar} ${tinggi}`,
    class: "vis-sarrus",
    role: "img",
    "aria-label": "Diagram aturan Sarrus: tiga diagonal turun bertanda plus dan tiga diagonal naik bertanda minus",
  });

  const defs = buat("defs");
  [
    ["merah", "#ef4444"],
    ["biru", "#3b82f6"],
  ].forEach(([nama, warna]) => {
    const marker = buat("marker", {
      id: `sarrus-${nama}-${id}`,
      viewBox: "0 0 10 10",
      refX: "8",
      refY: "5",
      markerWidth: "7",
      markerHeight: "7",
      orient: "auto-start-reverse",
    });
    marker.appendChild(buat("path", { d: "M0,0 L10,5 L0,10 z", fill: warna }));
    defs.appendChild(marker);
  });
  svg.appendChild(defs);

  const pos = (r, c) => ({ x: kiri + c * cw + cw / 2, y: atas + r * ch + ch / 2 });

  // garis tegak kiri dan pemisah matriks asli | kolom tambahan
  svg.appendChild(buat("line", { x1: kiri - 6, y1: atas - 8, x2: kiri - 6, y2: atas + ch * 3 + 8, class: "sarrus-garis" }));
  svg.appendChild(buat("line", { x1: kiri + cw * 3, y1: atas - 8, x2: kiri + cw * 3, y2: atas + ch * 3 + 8, class: "sarrus-garis" }));

  // angka: 3 kolom asli + kolom 1 dan 2 diulang (abu-abu)
  for (let r = 0; r < 3; r += 1) {
    for (let c = 0; c < 5; c += 1) {
      const p = pos(r, c);
      svg.appendChild(
        buat(
          "text",
          {
            x: p.x,
            y: p.y,
            class: c >= 3 ? "sarrus-angka sarrus-hantu" : "sarrus-angka",
          },
          formatNumber(m[r][c % 3]),
        ),
      );
    }
  }

  // Panah dibuat per ruas antar-angka (seperti gambar Sarrus di buku), jadi tidak menimpa angka tengah.
  const ruas = (p, q, warna, kelas, kepala) => {
    const dx = q.x - p.x;
    const dy = q.y - p.y;
    const panjang = Math.hypot(dx, dy);
    const ux = dx / panjang;
    const uy = dy / panjang;
    const potong = 23;
    const atribut = {
      x1: p.x + ux * potong,
      y1: p.y + uy * potong,
      x2: q.x - ux * (potong - (kepala ? 3 : 0)),
      y2: q.y - uy * (potong - (kepala ? 3 : 0)),
      class: `sarrus-panah ${kelas}`,
    };
    if (kepala) atribut["marker-end"] = `url(#sarrus-${warna}-${id})`;
    svg.appendChild(buat("line", atribut));
  };

  const rantai = (titik, warna, kelas) => {
    for (let i = 0; i < titik.length - 1; i += 1) {
      ruas(titik[i], titik[i + 1], warna, kelas, i === titik.length - 2);
    }
  };

  for (let s = 0; s < 3; s += 1) {
    rantai([pos(0, s), pos(1, s + 1), pos(2, s + 2)], "merah", "sarrus-turun");
    rantai([pos(2, s), pos(1, s + 1), pos(0, s + 2)], "biru", "sarrus-naik");
  }

  // tanda + di atas dan − di bawah
  for (let s = 0; s < 3; s += 1) {
    const p = pos(0, s);
    svg.appendChild(buat("text", { x: p.x, y: atas - 20, class: "sarrus-tanda sarrus-plus" }, "+"));
    svg.appendChild(buat("text", { x: p.x, y: atas + ch * 3 + 32, class: "sarrus-tanda sarrus-minus" }, "−"));
  }

  const wrap = document.createElement("div");
  wrap.className = "vis-wrap";
  wrap.appendChild(svg);
  wrap.appendChild(
    buatLegenda([
      { gaya: "turun", teks: "Diagonal turun (+): kalikan lalu jumlahkan" },
      { gaya: "naik", teks: "Diagonal naik (−): kalikan lalu kurangkan" },
      { gaya: "hantu", teks: "Kolom 1 dan 2 ditulis ulang di kanan" },
    ]),
  );
  if (visual.catatan) {
    const catatan = document.createElement("p");
    catatan.className = "vis-catatan";
    catatan.textContent = visual.catatan;
    wrap.appendChild(catatan);
  }
  return wrap;
}

function buatVisual(visual) {
  if (!visual || typeof visual !== "object") return null;
  try {
    if (visual.tipe === "deret") return buatDeret(visual);
    if (visual.tipe === "sarrus") return buatSarrus(visual);
  } catch (error) {
    console.warn("Visualisasi gagal ditampilkan:", error);
  }
  return null;
}

// Data soal (input) di riwayat -> deretan matriks
function buatVisualSoal(masukan) {
  if (!masukan || typeof masukan !== "object") return null;
  const item = [];
  Object.entries(masukan).forEach(([nama, nilai]) => {
    let matriks = null;
    if (Array.isArray(nilai) && nilai.length && Array.isArray(nilai[0])) matriks = nilai;
    else if (Array.isArray(nilai) && nilai.length) matriks = nilai.map((x) => [x]);
    if (matriks) item.push({ nama, matriks });
  });
  if (!item.length) return null;
  return buatDeret({ item });
}

// Keterangan langkah: baris perhitungan memakai huruf monospace agar mudah dibaca
function buatKeterangan(teks) {
  const kotak = document.createElement("div");
  kotak.className = "step-description";
  String(teks || "")
    .split("\n")
    .forEach((baris) => {
      if (!baris.trim()) {
        const jeda = document.createElement("div");
        jeda.className = "step-jeda";
        kotak.appendChild(jeda);
        return;
      }
      const el = document.createElement("div");
      const rumus = /^\s*[\[(]/.test(baris) || /\d\s*[=+×÷·]/.test(baris) || /\]\s*=/.test(baris);
      el.className = rumus ? "step-rumus" : "step-teks";
      el.textContent = baris;
      kotak.appendChild(el);
    });
  return kotak;
}

function displaySteps(steps, targetContainer = stepsList) {
  targetContainer.replaceChildren();
  steps.forEach((step, index) => {
    const card = document.createElement("div");
    card.className = "step-card";

    const judul = String(step.operasi || "Operasi");
    if (/^verifikasi/i.test(judul)) card.classList.add("step-verifikasi");
    else if (/^(hasil akhir|kesimpulan)/i.test(judul)) card.classList.add("step-hasil");

    const operation = document.createElement("div");
    operation.className = "step-operation";
    const nomor = document.createElement("span");
    nomor.className = "step-no";
    nomor.textContent = index + 1;
    const teksJudul = document.createElement("span");
    teksJudul.textContent = judul;
    operation.append(nomor, teksJudul);

    card.appendChild(operation);
    if (step.keterangan) card.appendChild(buatKeterangan(step.keterangan));

    const visual = buatVisual(step.visual);
    if (visual) card.appendChild(visual);

    if (Array.isArray(step.matriks)) {
      card.appendChild(createStepMatrix(step.matriks));
    }
    targetContainer.appendChild(card);
  });
}

/* ============================================
6. PERHITUNGAN OBE MATRIKS & OBE PERSAMAAN
============================================ */

async function solveMatrix() {
  hideError();
  let matrix;
  try {
    matrix = getMatrix();
  } catch (error) {
    showError(error.message);
    return;
  }

  solveButton.disabled = true;
  solveButton.textContent = "Menghitung...";

  try {
    const response = await fetch("/api/obe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ matriks: matrix }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Perhitungan gagal.");

    displayResult(data.hasil);
    displaySteps(data.langkah);
    emptyState.hidden = true;
    resultContent.hidden = false;
  } catch (error) {
    showError(error.message);
  } finally {
    solveButton.disabled = false;
    solveButton.textContent = "Hitung Matriks →";
  }
}

function createEquationInputs(count, previousValues = []) {
  if (!Number.isInteger(count) || count < 1 || count > 10) {
    throw new Error("Jumlah persamaan harus antara 1 sampai 10.");
  }
  equationInputs.replaceChildren();

  for (let i = 0; i < count; i++) {
    const wrapper = document.createElement("div");
    wrapper.style.display = "grid";
    wrapper.style.gap = "6px";

    const label = document.createElement("label");
    label.textContent = `Persamaan ${i + 1}`;
    label.htmlFor = `equation-${i}`;

    const input = document.createElement("input");
    input.type = "text";
    input.id = `equation-${i}`;
    input.className = "equation-input";
    input.placeholder = i === 0 ? "Contoh: 2x + y = 5" : "Contoh: x - y = 1";
    input.value = previousValues[i] || "";
    input.autocomplete = "off";
    input.spellcheck = false;

    wrapper.append(label, input);
    equationInputs.appendChild(wrapper);
  }
  currentEquationCount = count;
  equationCountInput.value = count;
}

function getEquationValues() {
  return Array.from(equationInputs.querySelectorAll("input")).map((input) => input.value.trim());
}

function resetEquationResult() {
  equationInitialMatrix.replaceChildren();
  equationResultMatrix.replaceChildren();
  equationSolution.replaceChildren();
  equationStepsList.replaceChildren();
  equationResultContent.hidden = true;
  equationEmptyState.hidden = false;
}

function showEquationError(message) {
  equationError.textContent = message;
}

function hideEquationError() {
  equationError.textContent = "";
}

function displayEquationMatrix(container, matrix) {
  container.replaceChildren();
  container.appendChild(createStepMatrix(matrix));
}

function displayEquationSolution(data) {
  equationSolution.replaceChildren();
  const heading = document.createElement("h3");
  heading.textContent = "Kesimpulan";
  equationSolution.appendChild(heading);

  const paragraph = document.createElement("p");
  if (data.status === "solusi_tunggal") {
    paragraph.textContent = "Sistem memiliki solusi tunggal.";
    equationSolution.appendChild(paragraph);
    const list = document.createElement("ul");
    data.variabel.forEach((variable) => {
      const item = document.createElement("li");
      item.textContent = `${variable} = ${formatNumber(data.solusi[variable])}`;
      list.appendChild(item);
    });
    equationSolution.appendChild(list);
  } else if (data.status === "banyak_solusi") {
    paragraph.textContent = `Sistem memiliki banyak solusi. Variabel bebas: ${data.variabel_bebas.join(", ")}.`;
    equationSolution.appendChild(paragraph);
  } else if (data.status === "tidak_ada_solusi") {
    paragraph.textContent = "Sistem tidak memiliki solusi karena persamaannya saling bertentangan.";
    equationSolution.appendChild(paragraph);
  } else {
    paragraph.textContent = "Status solusi tidak dikenali.";
    equationSolution.appendChild(paragraph);
  }
}

async function solveEquations() {
  hideEquationError();
  const equations = getEquationValues();
  if (equations.length === 0 || equations.some((value) => value === "")) {
    showEquationError("Semua kolom persamaan harus diisi.");
    return;
  }

  solveEquationsButton.disabled = true;
  solveEquationsButton.textContent = "Menghitung...";

  try {
    const response = await fetch("/api/persamaan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ persamaan: equations }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Perhitungan persamaan gagal.");

    displayEquationMatrix(equationInitialMatrix, data.matriks_awal);
    displayEquationMatrix(equationResultMatrix, data.hasil_rref);
    displayEquationSolution(data);
    displaySteps(data.langkah, equationStepsList);

    equationEmptyState.hidden = true;
    equationResultContent.hidden = false;
  } catch (error) {
    showEquationError(error.message);
  } finally {
    solveEquationsButton.disabled = false;
    solveEquationsButton.textContent = "Selesaikan →";
  }
}

applyEquationCountButton.addEventListener("click", () => {
  const previous = getEquationValues();
  const count = Number(equationCountInput.value);
  try {
    createEquationInputs(count, previous);
    resetEquationResult();
    hideEquationError();
  } catch (error) {
    showEquationError(error.message);
  }
});

clearEquationsButton.addEventListener("click", () => {
  createEquationInputs(currentEquationCount);
  resetEquationResult();
  hideEquationError();
});

solveEquationsButton.addEventListener("click", solveEquations);

function showError(message) {
  errorMessage.textContent = message;
}

function hideError() {
  errorMessage.textContent = "";
}

function setTheme(theme) {
  document.body.classList.toggle("light-mode", theme === "light");
  themeToggle.textContent = theme === "dark" ? "☀ Light Mode" : "☾ Dark Mode";
  localStorage.setItem("matrixTheme", theme);
}

function toggleTheme() {
  const isLight = document.body.classList.contains("light-mode");
  setTheme(isLight ? "dark" : "light");
}

applySizeButton.addEventListener("click", changeMatrixSize);
rowsInput.addEventListener("change", changeMatrixSize);
colsInput.addEventListener("change", changeMatrixSize);
solveButton.addEventListener("click", solveMatrix);
clearButton.addEventListener("click", clearMatrix);
themeToggle.addEventListener("click", toggleTheme);

/* ============================================
7. OPERASI MATRIKS & KALKULATOR EKSPRESI DINAMIS
============================================ */

function buildMatrixInputs(container, rows, cols, defaultIdentity = false, savedValues = []) {
  container.replaceChildren();
  container.style.setProperty("display", "grid", "important");
  container.style.setProperty("grid-template-columns", `repeat(${cols}, 65px)`, "important");
  container.style.width = "max-content";
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < cols; j++) {
      const inp = document.createElement("input");
      inp.type = "number";
      inp.step = "any";
      inp.className = "matrix-input";
      inp.placeholder = "0";
      if (savedValues[i] && savedValues[i][j] !== undefined) {
        inp.value = savedValues[i][j];
      } else {
        inp.value = defaultIdentity ? (i === j ? 1 : 0) : "";
      }
      container.appendChild(inp);
    }
  }
}

function snapshotGridValues(container, rows, cols) {
  if (!container) return [];
  const inputs = container.querySelectorAll("input");
  if (inputs.length !== rows * cols) return [];
  const data = [];
  for (let i = 0; i < rows; i++) {
    const row = [];
    for (let j = 0; j < cols; j++) {
      row.push(inputs[i * cols + j].value);
    }
    data.push(row);
  }
  return data;
}

function readMatrixInputs(container, rows, cols, label = "Matriks") {
  const inputs = container.querySelectorAll("input");
  if (inputs.length !== rows * cols) {
    throw new Error(`Ukuran ${label} tidak sesuai.`);
  }
  const matrix = [];
  for (let i = 0; i < rows; i++) {
    const row = [];
    for (let j = 0; j < cols; j++) {
      const raw = inputs[i * cols + j].value.trim();
      const val = raw === "" ? 0 : Number(raw);
      if (!Number.isFinite(val)) {
        throw new Error(`Elemen ${label} baris ${i + 1}, kolom ${j + 1} tidak valid.`);
      }
      row.push(val);
    }
    matrix.push(row);
  }
  return matrix;
}

function renderMatrixBox(container, matrix) {
  container.replaceChildren();
  matrix.forEach((row) => {
    const rowEl = document.createElement("div");
    rowEl.className = "result-row";
    row.forEach((val) => {
      const cell = document.createElement("span");
      cell.className = "result-cell";
      cell.style.minWidth = "54px";
      cell.textContent = formatNumber(val);
      rowEl.appendChild(cell);
    });
    container.appendChild(rowEl);
  });
}

function normalizeMatrixExpression(rawExpr) {
  let expr = String(rawExpr || "").trim();
  if (!expr) {
    throw new Error("Rumus ekspresi matriks tidak boleh kosong.");
  }
  // Ubah huruf transpose kecil ^t menjadi ^T
  expr = expr.replace(/\^\s*t\b/g, "^T");
  // Ubah perkalian implisit setelah ^T seperti A^T (A + B) menjadi A^T * (A + B)
  expr = expr.replace(/\^\s*T\s*\(/g, "^T * (");
  expr = expr.replace(/\^\s*T\s*([A-Z])/g, "^T * $1");
  return expr;
}

const opTypeSelect = document.getElementById("opTypeSelect");
const opMatrixCountWrapper = document.getElementById("opMatrixCountWrapper");
const opMatrixCountSelect = document.getElementById("opMatrixCountSelect");
const dynamicMatricesContainer = document.getElementById("dynamicMatricesContainer");
const opExpressionWrapper = document.getElementById("opExpressionWrapper");
const opExpressionInput = document.getElementById("opExpressionInput");
const opErrorMessage = document.getElementById("opErrorMessage");
const opEmptyState = document.getElementById("opEmptyState");
const opResultContent = document.getElementById("opResultContent");
const opResultMatrix = document.getElementById("opResultMatrix");
const opStepsList = document.getElementById("opStepsList");

const dynamicDims = {
  A: { r: 2, c: 2 },
  B: { r: 2, c: 2 },
  C: { r: 2, c: 2 },
  D: { r: 2, c: 2 },
};

function renderDynamicMatricesUI(resetValues = false) {
  const mode = opTypeSelect.value;
  const isExpr = mode === "ekspresi";
  opMatrixCountWrapper.hidden = !isExpr;
  opExpressionWrapper.hidden = !isExpr;

  const count = isExpr ? Number(opMatrixCountSelect.value) : 2;
  const letters = ["A", "B", "C", "D"].slice(0, count);

  const savedPerLetter = {};
  if (!resetValues) {
    ["A", "B", "C", "D"].forEach((ltr) => {
      const existingGrid = document.getElementById(`dynGrid_${ltr}`);
      if (existingGrid) {
        savedPerLetter[ltr] = snapshotGridValues(existingGrid, dynamicDims[ltr].r, dynamicDims[ltr].c);
      }
    });
  }

  dynamicMatricesContainer.replaceChildren();

  letters.forEach((letter) => {
    const block = document.createElement("div");

    const title = document.createElement("h3");
    title.textContent = `Matriks ${letter}`;
    block.appendChild(title);

    const sizeCtrl = document.createElement("div");
    sizeCtrl.className = "size-control";

    const divR = document.createElement("div");
    const lblR = document.createElement("label");
    lblR.textContent = `Baris ${letter}`;
    const inpR = document.createElement("input");
    inpR.type = "number";
    inpR.min = "1";
    inpR.max = "6";
    inpR.value = dynamicDims[letter].r;
    divR.append(lblR, inpR);

    const sep = document.createElement("span");
    sep.textContent = "×";

    const divC = document.createElement("div");
    const lblC = document.createElement("label");
    lblC.textContent = `Kolom ${letter}`;
    const inpC = document.createElement("input");
    inpC.type = "number";
    inpC.min = "1";
    inpC.max = "6";
    inpC.value = dynamicDims[letter].c;
    divC.append(lblC, inpC);

    const btnApply = document.createElement("button");
    btnApply.type = "button";
    btnApply.className = "primary-button";
    btnApply.style.padding = "10px 14px";
    btnApply.style.borderRadius = "8px";
    btnApply.textContent = `Terapkan ${letter}`;

    sizeCtrl.append(divR, sep, divC, btnApply);
    block.appendChild(sizeCtrl);

    const matBox = document.createElement("div");
    matBox.className = "matrix-container";
    const grid = document.createElement("div");
    grid.id = `dynGrid_${letter}`;
    grid.style.setProperty("display", "grid", "important");
    grid.style.gap = "9px";
    grid.style.margin = "auto";

    buildMatrixInputs(grid, dynamicDims[letter].r, dynamicDims[letter].c, false, savedPerLetter[letter] || []);

    const updateThisGrid = () => {
      const r = parseInt(inpR.value, 10);
      const c = parseInt(inpC.value, 10);
      if (!Number.isInteger(r) || !Number.isInteger(c) || r < 1 || r > 6 || c < 1 || c > 6) {
        opErrorMessage.textContent = `Ukuran Matriks ${letter} harus antara 1 sampai 6.`;
        return;
      }
      const prev = snapshotGridValues(grid, dynamicDims[letter].r, dynamicDims[letter].c);
      dynamicDims[letter] = { r, c };
      buildMatrixInputs(grid, r, c, false, prev);
      opErrorMessage.textContent = "";
    };

    btnApply.addEventListener("click", updateThisGrid);
    inpR.addEventListener("change", updateThisGrid);
    inpC.addEventListener("change", updateThisGrid);

    matBox.appendChild(grid);
    block.appendChild(matBox);
    dynamicMatricesContainer.appendChild(block);
  });
}

opTypeSelect.addEventListener("change", () => renderDynamicMatricesUI(false));
opMatrixCountSelect.addEventListener("change", () => renderDynamicMatricesUI(false));
renderDynamicMatricesUI(true);

document.getElementById("matrixOperationMethod").addEventListener("click", () => {
  opErrorMessage.textContent = "";
  opResultContent.hidden = true;
  opEmptyState.hidden = false;
  showPage(matrixOperationPage);
});

document.getElementById("backFromOperation").addEventListener("click", () => showPage(methodPage));

document.getElementById("clearOpButton").addEventListener("click", () => {
  renderDynamicMatricesUI(true);
  opExpressionInput.value = "";
  opErrorMessage.textContent = "";
  opResultContent.hidden = true;
  opEmptyState.hidden = false;
});

document.getElementById("solveOpButton").addEventListener("click", async () => {
  opErrorMessage.textContent = "";
  try {
    const mode = opTypeSelect.value;
    let endpoint = "/api/operasi";
    let payload = {};

    if (mode === "ekspresi") {
      const count = Number(opMatrixCountSelect.value);
      const letters = ["A", "B", "C", "D"].slice(0, count);
      const matriksDict = {};
      letters.forEach((letter) => {
        const grid = document.getElementById(`dynGrid_${letter}`);
        matriksDict[letter] = readMatrixInputs(grid, dynamicDims[letter].r, dynamicDims[letter].c, `Matriks ${letter}`);
      });
      endpoint = "/api/ekspresi";
      payload = {
        ekspresi: normalizeMatrixExpression(opExpressionInput.value),
        matriks_dict: matriksDict,
      };
    } else {
      const matA = readMatrixInputs(document.getElementById("dynGrid_A"), dynamicDims.A.r, dynamicDims.A.c, "Matriks A");
      const matB = readMatrixInputs(document.getElementById("dynGrid_B"), dynamicDims.B.r, dynamicDims.B.c, "Matriks B");
      endpoint = "/api/operasi";
      payload = {
        matriks_a: matA,
        matriks_b: matB,
        jenis: mode,
      };
    }

    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const contentType = res.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
      throw new Error("Server backend belum di-restart. Jalankan ulang 'python -m backend.app' di terminal VS Code.");
    }

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Perhitungan gagal.");

    renderMatrixBox(opResultMatrix, data.hasil);
    displaySteps(data.langkah, opStepsList);
    opEmptyState.hidden = true;
    opResultContent.hidden = false;
  } catch (err) {
    opErrorMessage.textContent = err.message;
  }
});

/* ============================================
8. INVERS, DETERMINAN, & TRANSPOSE (DENGAN OPSI BARIS × KOLOM)
============================================ */

let activeSingleMode = "invers";
let singleDim = { r: 3, c: 3 };

const singleRows = document.getElementById("singleRows");
const singleCols = document.getElementById("singleCols");
const singleColsWrapper = document.getElementById("singleColsWrapper");
const singleDimSep = document.getElementById("singleDimSep");
const singleGrid = document.getElementById("singleGrid");
const singleMethodWrapper = document.getElementById("singleMethodWrapper");
const singleSubMethod = document.getElementById("singleSubMethod");
const singleErrorMessage = document.getElementById("singleErrorMessage");
const singleEmptyState = document.getElementById("singleEmptyState");
const singleResultContent = document.getElementById("singleResultContent");
const singleResultLabel = document.getElementById("singleResultLabel");
const singleScalarBox = document.getElementById("singleScalarBox");
const singleResultMatrix = document.getElementById("singleResultMatrix");
const singleStepsList = document.getElementById("singleStepsList");

function openSingleMatrixMode(mode) {
  activeSingleMode = mode;
  singleErrorMessage.textContent = "";
  singleResultContent.hidden = true;
  singleEmptyState.hidden = false;
  singleScalarBox.hidden = true;
  singleResultMatrix.hidden = false;

  // Selalu tampilkan opsi Baris × Kolom di semua mode
  singleColsWrapper.hidden = false;
  singleDimSep.hidden = false;

  if (mode === "invers") {
    document.getElementById("singlePageBadge").textContent = "MATRIX INVERSE";
    document.getElementById("singlePageTitle").innerHTML = "Invers <span>Matriks</span>";
    document.getElementById("singlePageSubtitle").textContent = "Menghitung matriks kebalikan (A⁻¹) dari matriks persegi (Baris = Kolom).";
    document.getElementById("singleInputDesc").textContent = "Masukkan ukuran baris dan kolom matriks (syarat invers: matriks persegi n × n).";
    document.getElementById("singleEmptyIcon").textContent = "A⁻¹";
    singleMethodWrapper.hidden = false;
    singleSubMethod.innerHTML = `
      <option value="obe">Operasi Baris Elementer (OBE / Gauss-Jordan)</option>
      <option value="adjoin">Metode Adjoin (1/det(A) · Adj(A))</option>
    `;
    singleRows.value = 3;
    singleCols.value = 3;
    singleDim = { r: 3, c: 3 };
    buildMatrixInputs(singleGrid, 3, 3, true);
  } else if (mode === "determinan") {
    document.getElementById("singlePageBadge").textContent = "MATRIX DETERMINANT";
    document.getElementById("singlePageTitle").innerHTML = "Determinan <span>Matriks</span>";
    document.getElementById("singlePageSubtitle").textContent = "Menghitung nilai skalar determinan |A| dari matriks persegi (Baris = Kolom).";
    document.getElementById("singleInputDesc").textContent = "Masukkan ukuran baris dan kolom matriks (syarat determinan: matriks persegi n × n).";
    document.getElementById("singleEmptyIcon").textContent = "|A|";
    singleMethodWrapper.hidden = false;
    singleSubMethod.innerHTML = `
      <option value="kofaktor">Ekspansi Kofaktor (Semua Ordo n×n)</option>
      <option value="sarrus">Aturan Sarrus (Khusus Ordo 3×3)</option>
    `;
    singleRows.value = 3;
    singleCols.value = 3;
    singleDim = { r: 3, c: 3 };
    buildMatrixInputs(singleGrid, 3, 3, false);
  } else {
    document.getElementById("singlePageBadge").textContent = "MATRIX TRANSPOSE";
    document.getElementById("singlePageTitle").innerHTML = "Transpose <span>Matriks</span>";
    document.getElementById("singlePageSubtitle").textContent = "Menukar elemen baris menjadi kolom (Aᵀ) untuk ordo m × n.";
    document.getElementById("singleInputDesc").textContent = "Masukkan ukuran baris dan kolom matriks.";
    document.getElementById("singleEmptyIcon").textContent = "Aᵀ";
    singleMethodWrapper.hidden = true;
    singleRows.value = 2;
    singleCols.value = 3;
    singleDim = { r: 2, c: 3 };
    buildMatrixInputs(singleGrid, 2, 3, false);
  }

  showPage(singleMatrixPage);
}

document.getElementById("inverseMethod").addEventListener("click", () => openSingleMatrixMode("invers"));
document.getElementById("determinantMethod").addEventListener("click", () => openSingleMatrixMode("determinan"));
document.getElementById("transposeMethod").addEventListener("click", () => openSingleMatrixMode("transpose"));
document.getElementById("backFromSingle").addEventListener("click", () => showPage(methodPage));

function applySingleDimensionChange() {
  const r = parseInt(singleRows.value, 10);
  const c = parseInt(singleCols.value, 10);
  if (!Number.isInteger(r) || !Number.isInteger(c) || r < 1 || r > 6 || c < 1 || c > 6) {
    singleErrorMessage.textContent = "Ukuran baris dan kolom matriks harus antara 1 sampai 6.";
    return;
  }
  const prev = snapshotGridValues(singleGrid, singleDim.r, singleDim.c);
  singleDim = { r, c };
  buildMatrixInputs(singleGrid, r, c, false, prev);
  singleErrorMessage.textContent = "";
}

document.getElementById("applySingleSize").addEventListener("click", applySingleDimensionChange);
singleRows.addEventListener("change", applySingleDimensionChange);
singleCols.addEventListener("change", applySingleDimensionChange);

document.getElementById("clearSingleButton").addEventListener("click", () => {
  buildMatrixInputs(singleGrid, singleDim.r, singleDim.c, false);
  singleErrorMessage.textContent = "";
  singleResultContent.hidden = true;
  singleEmptyState.hidden = false;
});

document.getElementById("solveSingleButton").addEventListener("click", async () => {
  singleErrorMessage.textContent = "";
  try {
    // Validasi syarat matematis sebelum mengirim ke backend
    if ((activeSingleMode === "invers" || activeSingleMode === "determinan") && singleDim.r !== singleDim.c) {
      throw new Error(
        `Syarat Matematis Tidak Terpenuhi: Matriks berordo ${singleDim.r}×${singleDim.c} bukan matriks persegi. ` + `Perhitungan ${activeSingleMode === "invers" ? "Invers" : "Determinan"} mewajibkan jumlah Baris = Kolom (n × n).`,
      );
    }

    if (activeSingleMode === "determinan" && singleSubMethod.value === "sarrus" && (singleDim.r !== 3 || singleDim.c !== 3)) {
      throw new Error(`Syarat Metode Sarrus Tidak Terpenuhi: Aturan Sarrus hanya berlaku untuk matriks berordo 3×3 (matriks saat ini ${singleDim.r}×${singleDim.c}). Gunakan Ekspansi Kofaktor.`);
    }

    const mat = readMatrixInputs(singleGrid, singleDim.r, singleDim.c, "Matriks A");
    let endpoint = "/api/invers";
    const payload = { matriks: mat };

    if (activeSingleMode === "invers") {
      endpoint = "/api/invers";
      payload.metode = singleSubMethod.value;
    } else if (activeSingleMode === "determinan") {
      endpoint = "/api/determinan";
      payload.metode = singleSubMethod.value;
    } else {
      endpoint = "/api/transpose";
    }

    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const contentType = res.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
      throw new Error("Server backend tidak merespons JSON. Pastikan server Python aktif.");
    }

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Perhitungan gagal.");

    if (activeSingleMode === "determinan") {
      singleResultLabel.textContent = "Nilai Determinan |A|";
      singleScalarBox.textContent = `det(A) = ${formatNumber(data.determinan)}`;
      singleScalarBox.hidden = false;
      singleResultMatrix.hidden = true;
    } else {
      singleResultLabel.textContent = activeSingleMode === "invers" ? "Hasil Matriks Invers (A⁻¹)" : "Hasil Matriks Transpose (Aᵀ)";
      singleScalarBox.hidden = true;
      singleResultMatrix.hidden = false;
      renderMatrixBox(singleResultMatrix, data.hasil);
    }

    displaySteps(data.langkah, singleStepsList);
    singleEmptyState.hidden = true;
    singleResultContent.hidden = false;
  } catch (err) {
    singleErrorMessage.textContent = err.message;
  }
});

/* ============================================
9. METODE CRAMER (SPL)
============================================ */

let currentCramerN = 3;
const cramerInputModeSelect = document.getElementById("cramerInputMode");
const cramerSizeInput = document.getElementById("cramerSize");
const cramerVarSetSelect = document.getElementById("cramerVarSet");
const cramerMatrixWrapper = document.getElementById("cramerMatrixWrapper");
const cramerTextWrapper = document.getElementById("cramerTextWrapper");
const cramerTextArea = document.getElementById("cramerTextArea");
const cramerGrid = document.getElementById("cramerGrid");
const cramerErrorMessage = document.getElementById("cramerErrorMessage");
const cramerEmptyState = document.getElementById("cramerEmptyState");
const cramerResultContent = document.getElementById("cramerResultContent");
const cramerSolutionBox = document.getElementById("cramerSolutionBox");
const cramerStepsList = document.getElementById("cramerStepsList");

function getCramerVarNames(n) {
  const mode = cramerVarSetSelect.value;
  if (mode === "abc") return ["a", "b", "c", "d", "e"].slice(0, n);
  if (mode === "x123") return Array.from({ length: n }, (_, i) => `x${i + 1}`);
  return ["x", "y", "z", "w", "v"].slice(0, n);
}

function buildCramerGrid(n, savedRows = []) {
  cramerGrid.replaceChildren();
  const vars = getCramerVarNames(n);
  cramerGrid.style.setProperty("display", "grid", "important");
  cramerGrid.style.setProperty("grid-template-columns", `repeat(${n + 1}, 68px)`, "important");
  cramerGrid.style.width = "max-content";

  for (let j = 0; j < n; j++) {
    const lbl = document.createElement("div");
    lbl.style.textAlign = "center";
    lbl.style.fontSize = "12px";
    lbl.style.fontWeight = "bold";
    lbl.style.color = "var(--primary)";
    lbl.textContent = vars[j];
    cramerGrid.appendChild(lbl);
  }
  const lblB = document.createElement("div");
  lblB.style.textAlign = "center";
  lblB.style.fontSize = "12px";
  lblB.style.fontWeight = "bold";
  lblB.style.color = "var(--success)";
  lblB.textContent = "= b";
  cramerGrid.appendChild(lblB);

  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n + 1; j++) {
      const inp = document.createElement("input");
      inp.type = "number";
      inp.step = "any";
      inp.className = "matrix-input";
      inp.placeholder = j === n ? "b" : "0";
      if (j === n) inp.style.borderColor = "var(--success)";
      if (savedRows[i] && savedRows[i][j] !== undefined) {
        inp.value = savedRows[i][j];
      }
      cramerGrid.appendChild(inp);
    }
  }
  currentCramerN = n;
}

buildCramerGrid(3);

cramerInputModeSelect.addEventListener("change", () => {
  const isText = cramerInputModeSelect.value === "text";
  cramerMatrixWrapper.hidden = isText;
  cramerTextWrapper.hidden = !isText;
});

function parseLinearTextToMatrix(rawText, varNames) {
  const lines = rawText
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);
  const n = varNames.length;
  if (lines.length !== n) {
    throw new Error(`Jumlah persamaan harus ${n} baris sesuai jumlah variabel (${varNames.join(", ")}).`);
  }

  const matA = [];
  const vecB = [];

  lines.forEach((line, rowIdx) => {
    const parts = line.split("=");
    if (parts.length !== 2) {
      throw new Error(`Persamaan baris ${rowIdx + 1} harus memiliki satu tanda '='.`);
    }
    let lhs = parts[0].replace(/\s+/g, "");
    const rhsVal = Number(parts[1].trim());
    if (!Number.isFinite(rhsVal)) {
      throw new Error(`Konstanta ruas kanan pada baris ${rowIdx + 1} tidak valid.`);
    }

    if (!lhs.startsWith("+") && !lhs.startsWith("-")) {
      lhs = "+" + lhs;
    }

    const rowCoeffs = Array(n).fill(0);
    const termRegex = /([+-](?:\d+(?:\.\d+)?)?)([a-zA-Z]\d*)/g;
    let match;
    let matchedStr = "";

    while ((match = termRegex.exec(lhs)) !== null) {
      matchedStr += match[0];
      const coeffStr = match[1];
      const vName = match[2];
      const varIdx = varNames.indexOf(vName);
      if (varIdx === -1) {
        throw new Error(`Variabel '${vName}' pada baris ${rowIdx + 1} tidak sesuai dengan set (${varNames.join(", ")}).`);
      }
      let coeff = 1;
      if (coeffStr === "+") coeff = 1;
      else if (coeffStr === "-") coeff = -1;
      else coeff = Number(coeffStr);

      rowCoeffs[varIdx] += coeff;
    }

    if (matchedStr.length !== lhs.length) {
      throw new Error(`Format persamaan pada baris ${rowIdx + 1} tidak dikenali.`);
    }

    matA.push(rowCoeffs);
    vecB.push(rhsVal);
  });

  return { matA, vecB };
}

document.getElementById("cramerMethod").addEventListener("click", () => {
  cramerErrorMessage.textContent = "";
  cramerResultContent.hidden = true;
  cramerEmptyState.hidden = false;
  showPage(cramerPage);
});

document.getElementById("backFromCramer").addEventListener("click", () => showPage(methodPage));

function applyCramerDimensionChange() {
  const n = parseInt(cramerSizeInput.value, 10);
  if (!Number.isInteger(n) || n < 2 || n > 5) {
    cramerErrorMessage.textContent = "Jumlah variabel Cramer harus antara 2 sampai 5.";
    return;
  }
  const prev = snapshotGridValues(cramerGrid, currentCramerN, currentCramerN + 1);
  buildCramerGrid(n, prev);
  cramerErrorMessage.textContent = "";
}

document.getElementById("applyCramerSize").addEventListener("click", applyCramerDimensionChange);
cramerSizeInput.addEventListener("change", applyCramerDimensionChange);
cramerVarSetSelect.addEventListener("change", applyCramerDimensionChange);

document.getElementById("clearCramerButton").addEventListener("click", () => {
  buildCramerGrid(currentCramerN);
  cramerTextArea.value = "";
  cramerErrorMessage.textContent = "";
  cramerResultContent.hidden = true;
  cramerEmptyState.hidden = false;
});

document.getElementById("solveCramerButton").addEventListener("click", async () => {
  cramerErrorMessage.textContent = "";
  try {
    const n = parseInt(cramerSizeInput.value, 10);
    const vars = getCramerVarNames(n);
    let matA = [];
    let vecB = [];

    if (cramerInputModeSelect.value === "text") {
      const parsed = parseLinearTextToMatrix(cramerTextArea.value, vars);
      matA = parsed.matA;
      vecB = parsed.vecB;
    } else {
      const inputs = cramerGrid.querySelectorAll("input");
      for (let i = 0; i < n; i++) {
        const row = [];
        for (let j = 0; j < n; j++) {
          const raw = inputs[i * (n + 1) + j].value.trim();
          const val = raw === "" ? 0 : Number(raw);
          if (!Number.isFinite(val)) throw new Error(`Koefisien baris ${i + 1}, kolom ${j + 1} tidak valid.`);
          row.push(val);
        }
        const rawB = inputs[i * (n + 1) + n].value.trim();
        const valB = rawB === "" ? 0 : Number(rawB);
        if (!Number.isFinite(valB)) throw new Error(`Konstanta b baris ${i + 1} tidak valid.`);
        matA.push(row);
        vecB.push(valB);
      }
    }

    const res = await fetch("/api/cramer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        matriks: matA,
        konstanta: vecB,
        variabel: vars,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Perhitungan Cramer gagal.");

    cramerSolutionBox.replaceChildren();
    const detLine = document.createElement("div");
    detLine.style.marginBottom = "8px";
    detLine.style.color = "var(--muted)";
    detLine.textContent = `Determinan Utama (D) = ${formatNumber(data.determinan_utama)}`;
    cramerSolutionBox.appendChild(detLine);

    data.variabel.forEach((v) => {
      const line = document.createElement("div");
      line.style.fontSize = "16px";
      line.style.fontWeight = "bold";
      line.style.color = "var(--success)";
      line.textContent = `${v} = ${formatNumber(data.solusi[v])}`;
      cramerSolutionBox.appendChild(line);
    });

    displaySteps(data.langkah, cramerStepsList);
    cramerEmptyState.hidden = true;
    cramerResultContent.hidden = false;
  } catch (err) {
    cramerErrorMessage.textContent = err.message;
  }
});

/* ============================================
10. HALAMAN RIWAYAT DATABASE SQLITE
============================================ */

const historyListContainer = document.getElementById("historyListContainer");

async function loadHistoryFromSQLite() {
  historyListContainer.innerHTML = "<p style='color:var(--muted); font-size:12px;'>Memuat riwayat dari SQLite...</p>";
  try {
    const res = await fetch("/api/riwayat");
    const data = await res.json();
    if (!res.ok) throw new Error("Gagal mengambil data riwayat.");

    historyListContainer.replaceChildren();
    const list = data.riwayat || [];

    if (list.length === 0) {
      historyListContainer.innerHTML = `
        <div style="padding:25px; text-align:center; border:1px dashed var(--border); border-radius:12px;">
          <p style="color:var(--muted); font-size:13px;">Belum ada riwayat perhitungan tersimpan di database SQLite.</p>
        </div>
      `;
      return;
    }

    list.forEach((item) => {
      const card = document.createElement("div");
      card.className = "step-card";

      const header = document.createElement("div");
      header.style.display = "flex";
      header.style.justifyContent = "space-between";
      header.style.flexWrap = "wrap";
      header.style.gap = "8px";
      header.style.marginBottom = "6px";

      const title = document.createElement("strong");
      title.style.color = "var(--primary)";
      title.style.fontSize = "14px";
      title.textContent = `#${item.id} · [${item.kategori}] ${item.judul_soal}`;

      const time = document.createElement("span");
      time.style.color = "var(--muted)";
      time.style.fontSize = "11px";
      time.textContent = item.waktu;

      header.append(title, time);

      const summary = document.createElement("div");
      summary.style.color = "var(--success)";
      summary.style.fontWeight = "bold";
      summary.style.fontSize = "13px";
      summary.style.marginBottom = "8px";
      summary.textContent = `Hasil: ${item.ringkasan_hasil}`;

      card.append(header, summary);

      const soal = item.detail ? buatVisualSoal(item.detail.input) : null;
      if (soal) {
        const labelSoal = document.createElement("div");
        labelSoal.className = "history-label";
        labelSoal.textContent = "SOAL";
        card.append(labelSoal, soal);
      }

      if (item.detail && Array.isArray(item.detail.hasil)) {
        const labelHasil = document.createElement("div");
        labelHasil.className = "history-label";
        labelHasil.textContent = "HASIL";
        card.append(labelHasil, createStepMatrix(item.detail.hasil));
      }

      if (item.detail && Array.isArray(item.detail.langkah) && item.detail.langkah.length) {
        const rincian = document.createElement("details");
        rincian.className = "history-detail";

        const ringkas = document.createElement("summary");
        ringkas.textContent = `Lihat langkah penyelesaian & visualisasi (${item.detail.langkah.length} langkah)`;

        const isiLangkah = document.createElement("div");
        isiLangkah.className = "history-steps";

        let sudahDimuat = false;
        rincian.addEventListener("toggle", () => {
          if (rincian.open && !sudahDimuat) {
            displaySteps(item.detail.langkah, isiLangkah);
            sudahDimuat = true;
          }
        });

        rincian.append(ringkas, isiLangkah);
        card.appendChild(rincian);
      }

      historyListContainer.appendChild(card);
    });
  } catch (err) {
    historyListContainer.innerHTML = `<p style="color:var(--danger); font-size:12px;">${err.message}</p>`;
  }
}

document.getElementById("navHistoryBtn").addEventListener("click", () => {
  showPage(historyPage);
  loadHistoryFromSQLite();
});

document.getElementById("historyMethodCard").addEventListener("click", () => {
  showPage(historyPage);
  loadHistoryFromSQLite();
});

document.getElementById("backFromHistory").addEventListener("click", () => showPage(methodPage));
document.getElementById("refreshHistoryBtn").addEventListener("click", loadHistoryFromSQLite);

document.getElementById("clearHistoryBtn").addEventListener("click", async () => {
  await fetch("/api/riwayat", { method: "DELETE" });
  loadHistoryFromSQLite();
});

/* ============================================
11. INISIALISASI APLIKASI
============================================ */

showPage(introPage);

let savedTheme = "dark";
try {
  savedTheme = localStorage.getItem("matrixTheme") || "dark";
} catch (error) {
  console.warn("Penyimpanan tema tidak tersedia.");
}
setTheme(savedTheme);

const initialRows = Number(rowsInput.value) || 2;
const initialCols = Number(colsInput.value) || 3;
createMatrix(initialRows, initialCols);
createEquationInputs(currentEquationCount);
resetResult();

console.log("Lintrix (Opsi Dinamis + SQLite) berhasil dimuat!");

/* ============================================
12. DOWNLOAD RIWAYAT PDF (PILIH KATEGORI)
============================================ */

const downloadPdfBtn = document.getElementById("downloadPdfBtn");
const pdfModal = document.getElementById("pdfModal");
const pdfAll = document.getElementById("pdfAll");
const pdfCategoryBoxes = document.querySelectorAll(".pdf-cat");
const pdfSteps = document.getElementById("pdfSteps");
const pdfModalError = document.getElementById("pdfModalError");
const pdfCancelBtn = document.getElementById("pdfCancelBtn");
const pdfConfirmBtn = document.getElementById("pdfConfirmBtn");

function openPdfModal() {
  pdfAll.checked = true;
  pdfCategoryBoxes.forEach((box) => (box.checked = false));
  pdfSteps.checked = true;
  pdfModalError.textContent = "";
  pdfModal.hidden = false;
}

function closePdfModal() {
  pdfModal.hidden = true;
}

downloadPdfBtn.addEventListener("click", openPdfModal);
pdfCancelBtn.addEventListener("click", closePdfModal);

// klik area gelap di luar kotak -> tutup
pdfModal.addEventListener("click", (event) => {
  if (event.target === pdfModal) closePdfModal();
});

// tombol Esc -> tutup
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !pdfModal.hidden) closePdfModal();
});

// "Semua Kategori" dicentang -> kategori lain dikosongkan
pdfAll.addEventListener("change", () => {
  if (pdfAll.checked) {
    pdfCategoryBoxes.forEach((box) => (box.checked = false));
  } else if (![...pdfCategoryBoxes].some((box) => box.checked)) {
    pdfAll.checked = true;
  }
});

// kategori tertentu dicentang -> "Semua Kategori" otomatis mati
pdfCategoryBoxes.forEach((box) => {
  box.addEventListener("change", () => {
    const adaYangDipilih = [...pdfCategoryBoxes].some((item) => item.checked);
    pdfAll.checked = !adaYangDipilih;
  });
});

pdfConfirmBtn.addEventListener("click", async () => {
  const dipilih = [...pdfCategoryBoxes].filter((box) => box.checked).map((box) => box.value);
  const kategori = pdfAll.checked || dipilih.length === 0 ? "semua" : dipilih.join(",");
  const langkah = pdfSteps.checked ? "1" : "0";

  pdfModalError.textContent = "";
  pdfConfirmBtn.disabled = true;
  const teksAwal = pdfConfirmBtn.textContent;
  pdfConfirmBtn.textContent = "Membuat PDF...";

  try {
    const res = await fetch(`/api/riwayat/pdf?kategori=${encodeURIComponent(kategori)}&langkah=${langkah}`);

    if (!res.ok) {
      let pesan = "Gagal membuat PDF.";
      try {
        const data = await res.json();
        if (data.error) pesan = data.error;
      } catch (error) {
        /* abaikan */
      }
      throw new Error(pesan);
    }

    const blob = await res.blob();
    const cocok = /filename="?([^";]+)"?/.exec(res.headers.get("Content-Disposition") || "");
    const namaFile = cocok ? cocok[1] : "Lintrix_Riwayat.pdf";

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = namaFile;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);

    closePdfModal();
  } catch (error) {
    pdfModalError.textContent = error.message;
  } finally {
    pdfConfirmBtn.disabled = false;
    pdfConfirmBtn.textContent = teksAwal;
  }
});
