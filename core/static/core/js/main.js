function toggleTheme(){
    const html = document.documentElement;
    const current=html.getAttribute('data-theme');
    const next=current === 'dark'? 'light':'dark';
    html.setAttribute('data-theme',next);
    localStorage.setItem('theme',next);
}
//Load saved theme on page load
document.addEventListener('DOMContentLoaded',() => {
    const saved = localStorage.getite('theme') || 'light';
    document.documentElement.setAttribute('data-theme',saved);
});
