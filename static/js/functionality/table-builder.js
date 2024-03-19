import FilterManager from "./apply-filter";
import getDataAPI from "../services/server";
import loadStatistics from "./statistics-loader";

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
    const filterManager = new FilterManager(),
          {filterType, filterStatus, filterDateStart, filterDateEnd} = filterManager.setupFilter(),
          dataAPI = getDataAPI(`http://127.0.0.1:8000/medikom/tableDta?filterType=${filterType.trim()}&filterStatus=${filterStatus.trim()}&filterDateStart=${filterDateStart}&filterDateEnd=${filterDateEnd}`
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

    loadStatistics(dataAPI);
}

export default loadTable;

