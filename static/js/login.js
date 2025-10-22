document.addEventListener('DOMContentLoaded', function () {
    const studentToggle = document.getElementById('student-toggle');
    const teacherToggle = document.getElementById('teacher-toggle');
    const adminToggle = document.getElementById('admin-toggle');
    const identifierLabel = document.getElementById('identifier-label');
    const identifierInput = document.getElementById('identificador');
    const passwordGroup = document.getElementById('password-group');
    const passwordInput = document.getElementById('password');
    const userTypeInput = document.getElementById('user-type');
    const form = document.getElementById('login-form');

    studentToggle.addEventListener('click', function () {
        if (!this.classList.contains('active')) {
            resetToggleButtons();
            this.classList.add('active');
            identifierLabel.textContent = 'Matrícula';
            identifierInput.placeholder = 'Ingresa tu matrícula';
            userTypeInput.value = 'alumno';
            passwordGroup.style.display = 'none';
            passwordInput.removeAttribute('required');
            document.body.classList.remove('teacher-mode', 'admin-mode');
            document.body.classList.add('student-mode');
        }
    });

    teacherToggle.addEventListener('click', function () {
        if (!this.classList.contains('active')) {
            resetToggleButtons();
            this.classList.add('active');
            identifierLabel.textContent = 'CCT';
            identifierInput.placeholder = 'Ingresa tu CCT';
            userTypeInput.value = 'profesor';
            passwordGroup.style.display = 'none';
            passwordInput.removeAttribute('required');
            document.body.classList.remove('student-mode', 'admin-mode');
            document.body.classList.add('teacher-mode');
        }
    });

    adminToggle.addEventListener('click', function () {
        if (!this.classList.contains('active')) {
            resetToggleButtons();
            this.classList.add('active');
            identifierLabel.textContent = 'Usuario';
            identifierInput.placeholder = 'Ingresa tu usuario';
            userTypeInput.value = 'admin';
            passwordGroup.style.display = 'block';
            passwordInput.setAttribute('required', 'required');
            document.body.classList.remove('student-mode', 'teacher-mode');
            document.body.classList.add('admin-mode');
        }
    });

    function resetToggleButtons() {
        studentToggle.classList.remove('active');
        teacherToggle.classList.remove('active');
        adminToggle.classList.remove('active');
    }

    form.addEventListener('submit', function () {
        const submitBtn = document.querySelector('.submit-btn');
        submitBtn.classList.add('loading');
    });

    document.body.classList.add('student-mode');
});
