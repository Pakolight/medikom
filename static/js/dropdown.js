"use strict";


const control = document.querySelector('[data-tableControl]'),
    backFild = document.querySelector(".backFild")

let correntDropdown;


control.addEventListener("click", (event) =>{
    if (event.target && event.target.matches("div.dropdown__btn")){
        backFild.classList.add("fildOpen")
        correntDropdown = event.target.parentElement
        correntDropdown.classList.toggle('dropdown_close')
    }
    else if (event.target && event.target.matches("li.option")){
        correntDropdown.querySelector('h3').innerText = event.target.innerText
        correntDropdown.classList.toggle('dropdown_close')
        backFild.classList.remove("fildOpen")

    }

backFild.addEventListener('click', (e) =>{
    const dropdodowns =  document.querySelectorAll(".formsElements")
    dropdodowns.forEach((dropdown)=>{
        if (!dropdown.classList.contains("dropdown_close")){
            dropdown.classList.add('dropdown_close')
        }
    })
    backFild.classList.remove("fildOpen")
})

})

document.body.addEventListener("click", (event) => {
    console.log(event.target)
})
