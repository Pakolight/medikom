"use strict";
import formsElements from "./modules/forms-elements";
import loadStatistics from "./functionality/statistics-loader";
import loadTable from "./functionality/table-builder";
import FilterManager from "./functionality/apply-filter";


window.addEventListener("DOMContentLoaded", () =>{
    const filterManager = new FilterManager();
    formsElements();
    loadStatistics();
    loadTable();
    filterManager.loadCorenData();



    //  class TableWorck {
    //         constructor(typeOfApplication, successFilter, dаtеFilterStart, dаtеFilterEnd) {
    //             this.typeOfApplication = typeOfApplication;
    //             this.successFilter = successFilter;
    //             this.dаtеFilterStart = dаtеFilterStart;
    //             this.dаtеFilterEnd = dаtеFilterEnd;
    //         }
    //     }
    //
    // function buildTable(){
    //      console.log("Done")
    //      const tableRow = document.createElement("tr", ),
    //            table = document.querySelector(".table");
    //      tableRow.classList.add("ection-main__table","table")
    //      tableRow.innerHTML ="    <td>1</td>\n" +
    //          "                    <td>01-01-2024</td>\n" +
    //          "                    <td>Тип А</td>\n" +
    //          "                    <td>В обробці</td>\n" +
    //          "                    <td>Іванов Іван Іванович</td>"
    //      table.appendChild(tableRow)
    // }
    // function loadCorenData(){
    //     const now = new Date(),
    //           dateStart = new Date(),
    //           calendars = document.querySelectorAll(".dropdown__btn-calendar");
    //     dateStart.setMonth(-1)
    //     let dateNow = now.getDate().toString().padStart(2, '0'),
    //         monthNow = ((now.getMonth()+1).toString().padStart(2, '0')),
    //         yearNow = now.getFullYear(),
    //         datePast = dateStart.getDate().toString().padStart(2, '0'),
    //         monthPast = ((dateStart.getMonth()+1).toString().padStart(2, '0')),
    //         yearPast = dateStart.getFullYear();
    //     console.log(`${yearNow}-${monthNow}-${dateNow}`)
    //     calendars[0].value = `${yearPast}-${monthPast}-${datePast}`;
    //     calendars[1].value = `${yearNow}-${monthNow}-${dateNow}`;
    // }
    //
    //
    //
    // let objectForTable= new TableWorck()
    //
    // const control = document.querySelector('[data-tableControl]'),
    //     backFild = document.querySelector(".backFild")
    //
    // let correntDropdown;
    //
    //
    // control.addEventListener("click", (event) =>{
    //     if (event.target && event.target.matches("div.dropdown__btn")){
    //         backFild.classList.add("fildOpen");
    //         correntDropdown = event.target.parentElement;
    //         correntDropdown.classList.toggle('dropdown_close');
    //         correntDropdown.querySelector("ul").style.width = correntDropdown.offsetWidth + "px";
    //     }
    //     else if(event.target && event.target.matches("input.dropdown__btn-calendar")){
    //         const calendar = event.target
    //         const optionsType = calendar.name;
    //         calendar.addEventListener("click", (e) =>{
    //             console.log(e)
    //         })
    //         console.log(calendar)
    //         console.log(optionsType)
    //
    //     }
    //     else if (event.target && event.target.matches("li.option")){
    //         const optionsType = event.target.dataset.option,
    //               optionsText = event.target.innerText;
    //
    //         objectForTable[`${optionsType}`] = optionsText
    //         console.log(`in object fpr tabel =>>> ${objectForTable[`${optionsType}`]}`)
    //         correntDropdown.querySelector('h3').innerText = optionsText
    //         correntDropdown.classList.toggle('dropdown_close')
    //         backFild.classList.remove("fildOpen")
    //     }
    //
    //     backFild.addEventListener('click', (e) =>{
    //         const dropdodowns =  document.querySelectorAll(".drop")
    //         dropdodowns.forEach((dropdown)=>{
    //             if (!dropdown.classList.contains("dropdown_close")){
    //                 dropdown.classList.add('dropdown_close')
    //                 }
    //         })
    //         backFild.classList.remove("fildOpen")
    //     })
    //
    // })
    //
    // document.querySelector(".btn__generate").addEventListener("click", buildTable)
    // document.body.addEventListener("click", (event) => {
    //     console.log(event.target)
    // })
    //
    //
    //
    // loadCorenData();
})

