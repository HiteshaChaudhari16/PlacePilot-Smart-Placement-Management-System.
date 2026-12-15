"use strict";
(() => {
  const form = document.querySelector(".auth form");
  if (!form) return;
  const find = s => form.querySelector(s);
  const hero = document.querySelector(".hero");
  const playing = () => !document.documentElement.hasAttribute("data-stop");
  function selectRole(role) {
    document.body.dataset.role = role;
    hero.querySelectorAll("[data-copy]").forEach(node => {
      node.setAttribute("aria-hidden", String(node.dataset.copy !== role));
    });
    find("#signup").href = "/account/register/" + (role === "Company" ? role : "Student");
    find("#forgot").href = "/account/reset/" + role;
    if (find("#sample-user")) find("#sample-user").textContent = role.toLowerCase();
  }
  if (form.matches(".login")) {
    form.querySelectorAll(".tabs input").forEach(btn =>
      btn.addEventListener("change",() => selectRole(btn.value)));
    window.addEventListener("pageshow",()=>selectRole(find(".tabs input:checked").value));
  }
  const art = hero.querySelector(".constellation");
  hero.addEventListener("pointermove", e => {
    if (!playing() || e.pointerType !== "mouse") return;
    const area = hero.getBoundingClientRect();
    art.style.setProperty("--dx", ((e.clientX-area.left)/area.width-.5)*18+"px");
    art.style.setProperty("--dy", ((e.clientY-area.top)/area.height-.5)*18+"px");
  });
  hero.addEventListener("pointerleave", () => {
    art.style.removeProperty("--dx");
    art.style.removeProperty("--dy");
  });
  if (!form.matches(".wizard")) return;
  const input = name => form.elements.namedItem(name);
  const hints = {name:document.body.dataset.role==="Student"?"Enter your full name":"Enter company name",
    email:"name@example.org",phone:"Enter phone number",username:"Choose a username",password:"At least 10 characters",
    confirm:"Repeat your password",course:"MCA",cgpa:"8.50",skills:"Java, Python, MongoDB",
    industry:"Technology",city:"Pune",contact:"Enter recruiter name"};
  for (const [key,value] of Object.entries(hints)) {
    if (input(key)) input(key).placeholder = value;
  }
  for (const [key,min,max] of [["cgpa",0,10],["grad_year",2000,2100],["backlogs",0,100]]) {
    if (input(key)) Object.assign(input(key),{min,max});
  }
  const steps=[...form.querySelectorAll(".step")];
  const markers=[...form.querySelectorAll(".milestones li")];
  let current=0;
  function show(index, focus=true) {
    current=index;
    steps.forEach((step,i)=>{
      step.hidden=i!==current;
      markers[i].classList.toggle("done",i<index);
      if (i===index) markers[i].setAttribute("aria-current","step");
      else markers[i].removeAttribute("aria-current");
    });
    form.style.setProperty("--progress",100*(index+1)/steps.length+"%");
    find(".previous").hidden=index===0;
    find(".next").hidden=index===steps.length-1;
    find(".finish").hidden=!find(".next").hidden;
    if (focus) steps[index].querySelector("input").focus();
  }
  function validate(el) {
    const s=el.value.trim();
    let reason=el.required && el.value && !s ? "Please fill in this field." : "";
    if (el.name==="phone" && (!/^\+?[\d ()-]+$/.test(s)|| !/^\d{7,15}$/.test(s.replace(/\D/g,""))))
      reason="Enter a phone number with 7–15 digits.";
    if (el.name==="email" && s && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(s))
      reason="Enter a valid email address.";
    if (el.name==="username" && !/^[a-zA-Z0-9_.-]{3,40}$/.test(s))
      reason="Use 3–40 letters, numbers, dots, dashes or underscores.";
    if (["password","confirm"].includes(el.name)) {
      const pw=input("password"), repeat=input("confirm");
      const count=Array.from(pw.value).length, enough=count>=10 && !!pw.value.trim();
      const match=pw.value===repeat.value;
      pw.setCustomValidity(enough?"":"Choose at least 10 characters.");
      repeat.setCustomValidity(match?"":"Passwords do not match.");
      const label=find(".feedback");
      label.classList.toggle("good",enough && match);
      label.classList.toggle("mismatch",!!repeat.value && !match);
      find(".length i").style.width=Math.min(100,count*10)+"%";
      label.textContent=!enough?"Choose a password with at least 10 characters.":
        !repeat.value?"Length requirement met. Confirm your password.":match?"Passwords match.":"Passwords do not match.";
    } else el.setCustomValidity(reason);
  }
  form.querySelectorAll(".step input").forEach(el=>el.addEventListener("input",()=>validate(el)));
  function check(step,i) {
    for (const el of step.querySelectorAll("input")) {
      validate(el);
      if (!el.validity.valid) {
        if (i!==current) show(i,false);
        el.reportValidity();
        return false;
      }
    }
    return true;
  }
  function advance() {
    if (current<steps.length-1 && check(steps[current],current)) show(current+1);
  }
  find(".next").addEventListener("click",advance);
  find(".previous").addEventListener("click",()=>show(Math.max(0,current-1)));
  form.addEventListener("keydown",e=>{
    if (e.key==="Enter" && !e.isComposing && e.target.tagName==="INPUT" && current<steps.length-1) {
      e.preventDefault();
      advance();
    }
  });
  form.noValidate=true;
  form.addEventListener("submit",e=>{
    if (current<steps.length-1) {e.preventDefault();advance();}
    else if (!steps.every(check)) e.preventDefault();
  });
  show(0,false);
})();
