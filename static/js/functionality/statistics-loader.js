import FilterManager from "./apply-filter";
import getDataAPI from "../services/server";

const filterManager = new FilterManager(),
      {filterType, filterStatus, filterDateStart, filterDateEnd} = filterManager.setupFilter();

// return {
//       filterType: filterType,
//       filterStatus: filterStatus,
//       filterDateStart: filterDateStart,
//       filterDateEnd: filterDateEnd,
//     };
function loadStatistics(dataAPI= getDataAPI(`http://127.0.0.1:8000/medikom/tableDta?filterType=${filterType.trim()}&filterStatus=${filterStatus.trim()}&filterDateStart=${filterDateStart}&filterDateEnd=${filterDateEnd}`)){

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

export default loadStatistics