const ksh = n => "KSh " + Math.round(n).toLocaleString("en-KE");
const json = id => JSON.parse(document.getElementById(id).textContent);

const sheet = document.querySelector("[data-sheet]");
if (sheet) {
  const tiers = json("tiers"), out = sheet.querySelector("[data-total]");
  const update = () => {
    let kg = 0, cost = 0;
    sheet.querySelectorAll("[data-kg]").forEach(i => {
      const n = Math.max(0, parseInt(i.value) || 0);
      kg += n * i.dataset.kg; cost += n * i.dataset.price;
    });
    const off = tiers.filter(t => t[0] <= kg).pop()?.[1] || 0;
    out.textContent = kg ? `${kg.toLocaleString("en-KE")} kg, ${ksh(cost - Math.floor(cost * off / 100))}${off ? ` after ${off}% off` : ""}` : "No sacks entered yet";
  };
  sheet.addEventListener("input", update); update();
}

const county = document.querySelector("#co #id_county");
if (county) {
  const fees = json("fees"), grand = document.querySelector("[data-grand]");
  const update = () => {
    const z = fees[county.value];
    document.querySelector("[data-fee]").textContent = z ? ksh(z.fee) : "Choose a county";
    document.querySelector("[data-days]").textContent = z ? `Delivery usually takes ${z.days}.` : "";
    grand.textContent = ksh(+grand.dataset.goods + (z ? z.fee : 0));
  };
  county.addEventListener("change", update); update();
  const lpo = document.getElementById("id_lpo_number").closest(".field");
  const pay = () => { lpo.hidden = document.querySelector("[name=payment_method]:checked")?.value !== "lpo"; };
  document.getElementById("co").addEventListener("change", pay); pay();
}

const plan = document.querySelector("[data-planner]");
if (plan) {
  const v = id => Math.max(0, +document.getElementById(id).value || 0);
  const update = () => {
    const kg = Math.ceil(v("p1") * v("p2") * v("p3") * v("p4") / 1000);
    plan.elements.quantity_kg.value = Math.max(50, kg);
    plan.querySelector(".result").textContent = `About ${kg.toLocaleString("en-KE")} kg, or ${Math.ceil(kg / 50)} sacks of 50 kg`;
  };
  plan.addEventListener("input", update); update();
}
