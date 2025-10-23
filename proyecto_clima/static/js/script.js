document.addEventListener('DOMContentLoaded', function() {
    // Dynamic fields en add
    let numFields = 5;
    const fieldsDiv = document.getElementById('fields');
    const form = document.getElementById('add-form');
    if (fieldsDiv && form) {
        const addBtn = document.createElement('button');
        addBtn.type = 'button';
        addBtn.className = 'mt-4 bg-gray-500 text-white px-4 py-2 rounded hover:bg-gray-600';
        addBtn.innerHTML = '<i class="fas fa-plus mr-1"></i> + Campo';
        addBtn.onclick = function() {
            numFields++;
            const div = document.createElement('div');
            div.className = 'grid grid-cols-4 gap-4';
            div.innerHTML = `
                <input type="date" name="fecha${numFields}" required class="p-2 border rounded">
                <input type="time" name="hora${numFields}" required class="p-2 border rounded">
                <input type="number" name="temperatura${numFields}" step="0.1" placeholder="Temp" required class="p-2 border rounded">
                <input type="number" name="prob_lluvia${numFields}" placeholder="Prob %" required class="p-2 border rounded">
            `;
            fieldsDiv.appendChild(div);
            form.querySelector('input[name="num_registros"]').value = numFields;
        };
        form.appendChild(addBtn);
    }

    // Confirm delete
    const deleteLinks = document.querySelectorAll('a[href*="delete_clima"]');
    deleteLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (!confirm('¿Eliminar este registro?')) {
                e.preventDefault();
            }
        });
    });
});