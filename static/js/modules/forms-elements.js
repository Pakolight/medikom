function formsElements(){
    const control = document.querySelector('[data-tableControl]'),
          backFild = document.querySelector(".backFild")

    let correntDropdown;

    control.addEventListener("click", (event) => {
        if (event.target && event.target.matches("div.dropdown__btn")) {
            backFild.classList.add("fildOpen");
            correntDropdown = event.target.parentElement;
            correntDropdown.classList.toggle('dropdown_close');
            correntDropdown.querySelector("ul").style.width = correntDropdown.offsetWidth + "px";
        } else if (event.target && event.target.matches("li.option")) {
            const optionsText = event.target.innerText;
            correntDropdown.querySelector('h3').innerText = optionsText
            correntDropdown.classList.toggle('dropdown_close')
            backFild.classList.remove("fildOpen")
        }

        backFild.addEventListener('click', (e) => {
            const dropdodowns = document.querySelectorAll(".dropdown")
            dropdodowns.forEach((dropdown) => {
                if (!dropdown.classList.contains("dropdown_close")) {
                    dropdown.classList.add('dropdown_close')
                }
            })
            backFild.classList.remove("fildOpen")
        })

    })
}

export default formsElements;