/******/ (() => { // webpackBootstrap
/******/ 	"use strict";
/******/ 	var __webpack_modules__ = ({

/***/ "./static/js/functionality/apply-filter.js":
/*!*************************************************!*\
  !*** ./static/js/functionality/apply-filter.js ***!
  \*************************************************/
/***/ ((__unused_webpack_module, __webpack_exports__, __webpack_require__) => {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   "default": () => (__WEBPACK_DEFAULT_EXPORT__)
/* harmony export */ });
class FilterManager {
  constructor() {
    this.btnGenerate = document.querySelector(".btn__generate");
    this.calendars = document.querySelectorAll(".dropdown__btn-calendar");
    this.btnGenerate.addEventListener("click", this.setupFilter.bind(this));
  }

  loadCorenData() {
    const now = new Date();
    const dateStart = new Date();
    dateStart.setMonth(-1);
    let dateNow = now.getDate().toString().padStart(2, '0');
    let monthNow = ((now.getMonth() + 1).toString().padStart(2, '0'));
    let yearNow = now.getFullYear();
    let datePast = dateStart.getDate().toString().padStart(2, '0');
    let monthPast = ((dateStart.getMonth() + 1).toString().padStart(2, '0'));
    let yearPast = dateStart.getFullYear();
    // console.log(`${yearNow}-${monthNow}-${dateNow}`);
    this.calendars[0].value = `${yearPast}-${monthPast}-${datePast}`;
    this.calendars[1].value = `${yearNow}-${monthNow}-${dateNow}`;
  }

  setupFilter() {
    const dropdown = document.querySelectorAll(".dropdown");
    const filterType = dropdown[0].querySelector('h3').innerText;
    const filterStatus = dropdown[1].querySelector('h3').innerText;
    const filterDateStart = dropdown[2].querySelector('input').value;
    const filterDateEnd = dropdown[3].querySelector('input').value;
    return {
      filterType: filterType,
      filterStatus: filterStatus,
      filterDateStart: filterDateStart,
      filterDateEnd: filterDateEnd,
    };
  }
}

/* harmony default export */ const __WEBPACK_DEFAULT_EXPORT__ = (FilterManager);


/***/ }),

/***/ "./static/js/functionality/statistics-loader.js":
/*!******************************************************!*\
  !*** ./static/js/functionality/statistics-loader.js ***!
  \******************************************************/
/***/ ((__unused_webpack_module, __webpack_exports__, __webpack_require__) => {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   "default": () => (__WEBPACK_DEFAULT_EXPORT__)
/* harmony export */ });
/* harmony import */ var _apply_filter__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(/*! ./apply-filter */ "./static/js/functionality/apply-filter.js");
/* harmony import */ var _services_server__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(/*! ../services/server */ "./static/js/services/server.js");



const filterManager = new _apply_filter__WEBPACK_IMPORTED_MODULE_0__["default"](),
      {filterType, filterStatus, filterDateStart, filterDateEnd} = filterManager.setupFilter();

// return {
//       filterType: filterType,
//       filterStatus: filterStatus,
//       filterDateStart: filterDateStart,
//       filterDateEnd: filterDateEnd,
//     };
function loadStatistics(dataAPI= (0,_services_server__WEBPACK_IMPORTED_MODULE_1__["default"])(`http://127.0.0.1:8000/medikom/tableDta?filterType=${filterType.trim()}&filterStatus=${filterStatus.trim()}&filterDateStart=${filterDateStart}&filterDateEnd=${filterDateEnd}`)){

        dataAPI.then(statistic =>{
        const visitedByBot = document.querySelector("[data-visitedByBot]"),
              appointments = document.querySelector("[data-appointments]"),
              aidCalls = document.querySelector("[data-aidCalls]"),
              intervention = document.querySelector("[data-intervention]"),
              filterrViwes = document.querySelector("[data-filterrViwes]");

        visitedByBot.innerHTML = statistic["monitorsData"].visitedByBot;
        function assingText(element, values){
             console.log("data appointmens")

            const {total, success, blocked} = values
            element.querySelector("#success").innerHTML = success;
            element.querySelector("#total").innerHTML = total;
            element.querySelector("#blocked").innerHTML = blocked;
        }

        assingText(appointments, statistic["monitorsData"].appointments);
        assingText(aidCalls, statistic["monitorsData"].aidCalls);
        assingText(intervention, statistic["monitorsData"].interventions);
        assingText(filterrViwes, statistic['filterrViwes'])
        console.log(statistic['filterrViwes'])
    })
}

/* harmony default export */ const __WEBPACK_DEFAULT_EXPORT__ = (loadStatistics);

/***/ }),

/***/ "./static/js/functionality/table-builder.js":
/*!**************************************************!*\
  !*** ./static/js/functionality/table-builder.js ***!
  \**************************************************/
/***/ ((__unused_webpack_module, __webpack_exports__, __webpack_require__) => {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   "default": () => (__WEBPACK_DEFAULT_EXPORT__)
/* harmony export */ });
/* harmony import */ var _apply_filter__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(/*! ./apply-filter */ "./static/js/functionality/apply-filter.js");
/* harmony import */ var _services_server__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(/*! ../services/server */ "./static/js/services/server.js");
/* harmony import */ var _statistics_loader__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(/*! ./statistics-loader */ "./static/js/functionality/statistics-loader.js");




const generateBtn = document.querySelector(".btn__generate")
generateBtn.addEventListener("click", loadTable)

function loadTableHead(){
    const table = document.querySelector("table"),
              tr  = document.createElement("tr");
        table.innerHTML = ""
        tr.innerHTML = "<tr >\n" +
            "                    <th>Номер</th>\n" +
            "                    <th>Дата звернення</th>\n" +
            "                    <th>Тип виклику</th>\n" +
            "                    <th>Статус</th>\n" +
            "                    <th>ПIП</th>\n" +
            "                </tr>";
        table.appendChild(tr)
}
function loadTable(){
    const filterManager = new _apply_filter__WEBPACK_IMPORTED_MODULE_0__["default"](),
          {filterType, filterStatus, filterDateStart, filterDateEnd} = filterManager.setupFilter(),
          dataAPI = (0,_services_server__WEBPACK_IMPORTED_MODULE_1__["default"])(`http://127.0.0.1:8000/medikom/tableDta?filterType=${filterType.trim()}&filterStatus=${filterStatus.trim()}&filterDateStart=${filterDateStart}&filterDateEnd=${filterDateEnd}`
                                            );
    dataAPI.then(dataTable =>{
        const table = document.querySelector("table");
        loadTableHead();
        (function (){
            let num = 1;
            console.log(`Data from server in table bilder`)
            console.log(dataTable)
            try{
                            dataTable["tableDta"].forEach((rowData) =>{
                                const tableRow = document.createElement("tr", );
                                tableRow.classList.add("ection-main__table","table")
                                tableRow.innerHTML =`<td>${num}</td>
                                                     <td>${rowData.dateOfRequest}</td>
                                                     <td>${rowData.typeOfRequest}</td>
                                                     <td>${rowData.statusOfRequest}</td>
                                                     <td>${rowData.fullName}</td>`
                                table.appendChild(tableRow)
                                num++
                            })}catch(error){
                 console.log("Data is not Exist")
            }
        }())
    })

    ;(0,_statistics_loader__WEBPACK_IMPORTED_MODULE_2__["default"])(dataAPI);
}

/* harmony default export */ const __WEBPACK_DEFAULT_EXPORT__ = (loadTable);

/***/ }),

/***/ "./static/js/modules/forms-elements.js":
/*!*********************************************!*\
  !*** ./static/js/modules/forms-elements.js ***!
  \*********************************************/
/***/ ((__unused_webpack_module, __webpack_exports__, __webpack_require__) => {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   "default": () => (__WEBPACK_DEFAULT_EXPORT__)
/* harmony export */ });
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

/* harmony default export */ const __WEBPACK_DEFAULT_EXPORT__ = (formsElements);

/***/ }),

/***/ "./static/js/services/server.js":
/*!**************************************!*\
  !*** ./static/js/services/server.js ***!
  \**************************************/
/***/ ((__unused_webpack_module, __webpack_exports__, __webpack_require__) => {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   "default": () => (__WEBPACK_DEFAULT_EXPORT__)
/* harmony export */ });

const getData = async url => {
     const res =  await fetch(url, {
         method: "GET",
         headers: {
             Authorization: "token 7c2d61c86c14d47a8446d218df735f048914e74f"
         }
     });
     console.log("DATA FROM SERVER")
     console.log(res)
     if (!res.ok) {
            throw new Error `Could not fetch ${url}, status: ${res.status})`;
     }
     return await res.json()
}
 function  getDataAPI(url){
     const result =  getData(url)
         .catch(() => {
            console.log("Fail GET request")
        })
    return result
}

/* harmony default export */ const __WEBPACK_DEFAULT_EXPORT__ = (getDataAPI);

/***/ })

/******/ 	});
/************************************************************************/
/******/ 	// The module cache
/******/ 	var __webpack_module_cache__ = {};
/******/ 	
/******/ 	// The require function
/******/ 	function __webpack_require__(moduleId) {
/******/ 		// Check if module is in cache
/******/ 		var cachedModule = __webpack_module_cache__[moduleId];
/******/ 		if (cachedModule !== undefined) {
/******/ 			return cachedModule.exports;
/******/ 		}
/******/ 		// Create a new module (and put it into the cache)
/******/ 		var module = __webpack_module_cache__[moduleId] = {
/******/ 			// no module.id needed
/******/ 			// no module.loaded needed
/******/ 			exports: {}
/******/ 		};
/******/ 	
/******/ 		// Execute the module function
/******/ 		__webpack_modules__[moduleId](module, module.exports, __webpack_require__);
/******/ 	
/******/ 		// Return the exports of the module
/******/ 		return module.exports;
/******/ 	}
/******/ 	
/************************************************************************/
/******/ 	/* webpack/runtime/define property getters */
/******/ 	(() => {
/******/ 		// define getter functions for harmony exports
/******/ 		__webpack_require__.d = (exports, definition) => {
/******/ 			for(var key in definition) {
/******/ 				if(__webpack_require__.o(definition, key) && !__webpack_require__.o(exports, key)) {
/******/ 					Object.defineProperty(exports, key, { enumerable: true, get: definition[key] });
/******/ 				}
/******/ 			}
/******/ 		};
/******/ 	})();
/******/ 	
/******/ 	/* webpack/runtime/hasOwnProperty shorthand */
/******/ 	(() => {
/******/ 		__webpack_require__.o = (obj, prop) => (Object.prototype.hasOwnProperty.call(obj, prop))
/******/ 	})();
/******/ 	
/******/ 	/* webpack/runtime/make namespace object */
/******/ 	(() => {
/******/ 		// define __esModule on exports
/******/ 		__webpack_require__.r = (exports) => {
/******/ 			if(typeof Symbol !== 'undefined' && Symbol.toStringTag) {
/******/ 				Object.defineProperty(exports, Symbol.toStringTag, { value: 'Module' });
/******/ 			}
/******/ 			Object.defineProperty(exports, '__esModule', { value: true });
/******/ 		};
/******/ 	})();
/******/ 	
/************************************************************************/
var __webpack_exports__ = {};
// This entry need to be wrapped in an IIFE because it need to be isolated against other modules in the chunk.
(() => {
/*!****************************!*\
  !*** ./static/js/index.js ***!
  \****************************/
__webpack_require__.r(__webpack_exports__);
/* harmony import */ var _modules_forms_elements__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(/*! ./modules/forms-elements */ "./static/js/modules/forms-elements.js");
/* harmony import */ var _functionality_statistics_loader__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(/*! ./functionality/statistics-loader */ "./static/js/functionality/statistics-loader.js");
/* harmony import */ var _functionality_table_builder__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(/*! ./functionality/table-builder */ "./static/js/functionality/table-builder.js");
/* harmony import */ var _functionality_apply_filter__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(/*! ./functionality/apply-filter */ "./static/js/functionality/apply-filter.js");







window.addEventListener("DOMContentLoaded", () =>{
    const filterManager = new _functionality_apply_filter__WEBPACK_IMPORTED_MODULE_3__["default"]();
    (0,_modules_forms_elements__WEBPACK_IMPORTED_MODULE_0__["default"])();
    (0,_functionality_statistics_loader__WEBPACK_IMPORTED_MODULE_1__["default"])();
    (0,_functionality_table_builder__WEBPACK_IMPORTED_MODULE_2__["default"])();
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


})();

/******/ })()
;
//# sourceMappingURL=bundle.js.map