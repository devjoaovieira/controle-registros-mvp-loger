document.addEventListener("DOMContentLoaded", () => {
  const inputTitulo = document.getElementById("titulo");
  if (inputTitulo) {
    const contador = document.createElement("small");
    contador.className = "field-hint";
    contador.setAttribute("aria-live", "polite");
    const atualizar = () => {
      contador.textContent = ${inputTitulo.value.length}/150 caracteres;
    };
    inputTitulo.insertAdjacentElement("afterend", contador);
    inputTitulo.addEventListener("input", atualizar);
    atualizar();
  }

  document.querySelectorAll(".status-tag").forEach((tag) => {
    const texto = tag.textContent.trim();
    if (texto.includes("Pendente")) tag.classList.add("status-pendente");
    else if (texto.includes("Em andamento")) tag.classList.add("status-em-andamento");
    else if (texto.includes("Concluído")) tag.classList.add("status-concluido");
  });
});