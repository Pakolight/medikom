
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

export default getDataAPI;