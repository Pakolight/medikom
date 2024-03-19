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

export default FilterManager;
