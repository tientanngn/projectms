// API Base URL
const API_BASE = 'http://localhost:5000/api';

// Global state
let currentUser = null;
let socket = null;
let currentTasks = [];
let currentProjects = [];
let currentProjectId = null; // For project board view
let draggedTask = null; // For drag & drop

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    checkAuthStatus();
    setupEventListeners();
});

// Check authentication status
async function checkAuthStatus() {
    try {
        const response = await fetch(`${API_BASE}/current_user`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            currentUser = data.user;
            showAuthenticatedUI();
            initializeSocketIO();
            loadInitialData();
        } else {
            showAuthUI();
        }
    } catch (error) {
        console.error('Auth check failed:', error);
        showAuthUI();
    }
}

// Setup event listeners
function setupEventListeners() {
    // Login form
    document.getElementById('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        await login();
    });
    
    // Register form
    document.getElementById('registerForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        await register();
    });
}

// Show authentication UI
function showAuthUI() {
    const authSection = document.getElementById('authSection');
    if (authSection) {
        authSection.style.display = 'flex'; // Use flex to maintain centering
    }
    hideAllSections();
}

// Show authenticated UI
function showAuthenticatedUI() {
    document.getElementById('authSection').style.display = 'none';
    document.getElementById('userInfo').textContent = `Welcome, ${currentUser.username}`;
    showDashboard();
}

// Authentication functions
async function login() {
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    const remember = document.getElementById('rememberMe').checked;
    
    try {
        const response = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ email, password, remember })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            showAuthenticatedUI();
            initializeSocketIO();
            loadInitialData();
            showMessage('Login successful!', 'success');
        } else {
            showMessage(data.error || 'Login failed', 'danger');
        }
    } catch (error) {
        showMessage('Connection error. Please try again.', 'danger');
    }
}

async function register() {
    const username = document.getElementById('registerUsername').value;
    const email = document.getElementById('registerEmail').value;
    const password = document.getElementById('registerPassword').value;
    
    try {
        const response = await fetch(`${API_BASE}/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ username, email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            showAuthenticatedUI();
            initializeSocketIO();
            loadInitialData();
            showMessage('Registration successful!', 'success');
        } else {
            showMessage(data.error || 'Registration failed', 'danger');
        }
    } catch (error) {
        showMessage('Connection error. Please try again.', 'danger');
    }
}

async function logout() {
    try {
        await fetch(`${API_BASE}/logout`, {
            method: 'POST',
            credentials: 'include'
        });
        
        if (socket) {
            socket.disconnect();
            socket = null;
        }
        
        currentUser = null;
        showAuthUI();
        showMessage('Logged out successfully', 'info');
    } catch (error) {
        console.error('Logout error:', error);
    }
}

// Socket.IO initialization
function initializeSocketIO() {
    if (socket) {
        socket.disconnect();
    }
    
    socket = io('http://localhost:5000', {
        withCredentials: true,
        transports: ['websocket', 'polling']
    });
    
    socket.on('connect', () => {
        console.log('Connected to server');
        showRealTimeIndicator('Connected');
    });
    
    socket.on('connected', (data) => {
        console.log('Socket connected:', data);
    });
    
    socket.on('task_update', (data) => {
        console.log('Task update received:', data);
        showRealTimeIndicator('Task updated in real-time!');
        
        if (data.type === 'task_created' || data.type === 'task_updated' || data.type === 'status_changed' || data.type === 'task_moved') {
            // Reload current view
            if (currentProjectId && document.getElementById('projectBoardSection').style.display !== 'none') {
                loadProjectBoard(currentProjectId);
            } else {
                loadMyTasks();
            }
            loadDashboard();
        } else if (data.type === 'task_deleted') {
            if (currentProjectId && document.getElementById('projectBoardSection').style.display !== 'none') {
                loadProjectBoard(currentProjectId);
            } else {
                loadMyTasks();
            }
            loadDashboard();
        }
        
        if (data.notification) {
            loadNotifications();
        }
    });
    
    socket.on('project_update', (data) => {
        console.log('Project update received:', data);
        if (currentProjectId && data.project_id === currentProjectId) {
            if (data.type === 'task_moved' || data.type === 'task_created' || data.type === 'task_updated') {
                loadProjectBoard(currentProjectId);
            }
        }
    });
    
    socket.on('notification', (data) => {
        console.log('Notification received:', data);
        showRealTimeIndicator('New notification!');
        loadNotifications();
    });
    
    socket.on('disconnect', () => {
        console.log('Disconnected from server');
    });
}

// Show real-time indicator
function showRealTimeIndicator(message) {
    let indicator = document.getElementById('realTimeIndicator');
    if (!indicator) {
        indicator = document.createElement('div');
        indicator.id = 'realTimeIndicator';
        indicator.className = 'real-time-indicator';
        document.body.appendChild(indicator);
    }
    
    indicator.textContent = message;
    indicator.style.display = 'block';
    
    setTimeout(() => {
        indicator.style.display = 'none';
    }, 3000);
}

// Navigation functions
function showDashboard() {
    hideAllSections();
    document.getElementById('dashboardSection').style.display = 'block';
    updateActiveNav('dashboard');
    loadDashboard();
}

function showProjects() {
    hideAllSections();
    document.getElementById('projectsSection').style.display = 'block';
    updateActiveNav('projects');
    loadProjects();
}

function showMyTasks() {
    hideAllSections();
    document.getElementById('myTasksSection').style.display = 'block';
    updateActiveNav('my-tasks');
    loadMyTasks();
}

function showProjectBoard(projectId) {
    if (!projectId) {
        console.error('Project ID is required');
        return;
    }
    currentProjectId = projectId;
    hideAllSections();
    const boardSection = document.getElementById('projectBoardSection');
    if (boardSection) {
        boardSection.style.display = 'block';
    }
    updateActiveNav('projects');
    loadProjectBoard(projectId);
}

function showProjectDashboard(projectId) {
    currentProjectId = projectId;
    hideAllSections();
    document.getElementById('projectDashboardSection').style.display = 'block';
    updateActiveNav('projects');
    loadProjectDashboard(projectId);
}

function hideAllSections() {
    // Safely hide all sections (check if element exists first)
    const sections = [
        'dashboardSection',
        'projectsSection',
        'myTasksSection',
        'projectBoardSection',
        'projectDashboardSection',
        'tasksSection' // Legacy section, might still exist
    ];
    
    sections.forEach(sectionId => {
        const element = document.getElementById(sectionId);
        if (element) {
            element.style.display = 'none';
        }
    });
}

function updateActiveNav(active) {
    document.querySelectorAll('.navbar-nav .nav-link').forEach(link => {
        link.classList.remove('active');
    });
}

// Load initial data
async function loadInitialData() {
    await Promise.all([
        loadDashboard(),
        loadProjects(),
        loadNotifications()
    ]);
}

// Dashboard functions
async function loadDashboard() {
    try {
        const response = await fetch(`${API_BASE}/tasks`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            currentTasks = data.tasks;
            
            const stats = calculateStats(currentTasks);
            document.getElementById('totalTasksCount').textContent = stats.total;
            document.getElementById('inProgressCount').textContent = stats.inProgress;
            document.getElementById('completedCount').textContent = stats.completed;
            document.getElementById('dueSoonCount').textContent = stats.dueSoon;
        }
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

function calculateStats(tasks) {
    const now = new Date();
    const tomorrow = new Date(now.getTime() + 24 * 60 * 60 * 1000);
    
    return {
        total: tasks.length,
        inProgress: tasks.filter(t => t.status === 'in_progress').length,
        completed: tasks.filter(t => t.status === 'done').length,
        dueSoon: tasks.filter(t => {
            if (!t.due_date) return false;
            const dueDate = new Date(t.due_date);
            return dueDate >= now && dueDate <= tomorrow && t.status !== 'done';
        }).length
    }
}

// Task functions
async function loadTasks() {
    try {
        const status = document.getElementById('statusFilter')?.value || '';
        const projectId = document.getElementById('projectFilter')?.value || '';
        
        let url = `${API_BASE}/tasks?`;
        if (status) url += `status=${status}&`;
        if (projectId) url += `project_id=${projectId}&`;
        
        const response = await fetch(url, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            currentTasks = data.tasks;
            displayTasks(currentTasks);
        }
    } catch (error) {
        console.error('Error loading tasks:', error);
        showMessage('Error loading tasks', 'danger');
    }
}

function displayTasks(tasks) {
    const container = document.getElementById('tasksList');
    container.innerHTML = '';
    
    if (tasks.length === 0) {
        container.innerHTML = '<div class="col-12"><div class="alert alert-info">No tasks found</div></div>';
        return;
    }
    
    tasks.forEach(task => {
        const taskCard = createTaskCard(task);
        container.appendChild(taskCard);
    });
}

function createTaskCard(task) {
    const col = document.createElement('div');
    col.className = 'col-md-6 col-lg-4';
    
    const dueDate = task.due_date ? new Date(task.due_date) : null;
    const isOverdue = dueDate && dueDate < new Date() && task.status !== 'done';
    const isDueSoon = dueDate && dueDate > new Date() && dueDate < new Date(Date.now() + 24 * 60 * 60 * 1000);
    
    col.innerHTML = `
        <div class="card task-card" onclick="showEditTaskModal(${task.id})">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <h5 class="card-title">${escapeHtml(task.title)}</h5>
                    <span class="badge task-status-badge status-${task.status}">${task.status.replace('_', ' ')}</span>
                </div>
                <p class="card-text text-muted small">${escapeHtml(task.description || 'No description')}</p>
                <div class="d-flex justify-content-between align-items-center mt-3">
                    <span class="badge priority-badge priority-${task.priority}">${task.priority}</span>
                    ${dueDate ? `
                        <span class="badge due-date-badge ${isOverdue ? 'due-date-overdue' : isDueSoon ? 'due-date-soon' : 'due-date-normal'}">
                            <i class="bi bi-calendar"></i> ${formatDate(dueDate)}
                        </span>
                    ` : ''}
                </div>
                ${task.project_id ? `<div class="mt-2"><small class="text-muted"><i class="bi bi-folder"></i> Project #${task.project_id}</small></div>` : ''}
                <div class="mt-2">
                    <button class="btn btn-sm btn-danger" onclick="event.stopPropagation(); deleteTask(${task.id})">
                        <i class="bi bi-trash"></i> Delete
                    </button>
                </div>
            </div>
        </div>
    `;
    
    return col;
}

async function showCreateTaskModal() {
    await loadProjectsForSelect();
    const modal = new bootstrap.Modal(document.getElementById('createTaskModal'));
    document.getElementById('createTaskForm').reset();
    modal.show();
}

async function createTask() {
    const title = document.getElementById('taskTitle').value;
    const description = document.getElementById('taskDescription').value;
    const status = document.getElementById('taskStatus').value;
    const priority = document.getElementById('taskPriority').value;
    const dueDate = document.getElementById('taskDueDate').value;
    const projectId = document.getElementById('taskProject').value;
    
    if (!projectId) {
        showMessage('Project is required', 'danger');
        return;
    }
    
    const taskData = {
        title,
        description,
        status,
        priority,
        project_id: parseInt(projectId)
    };
    
    if (dueDate) {
        taskData.due_date = new Date(dueDate).toISOString();
    }
    
    try {
        const response = await fetch(`${API_BASE}/tasks`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify(taskData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('createTaskModal')).hide();
            showMessage('Task created successfully!', 'success');
            
            // Reload appropriate view
            if (currentProjectId && document.getElementById('projectBoardSection').style.display !== 'none') {
                loadProjectBoard(currentProjectId);
            } else {
                loadMyTasks();
            }
            loadDashboard();
        } else {
            showMessage(data.error || 'Failed to create task', 'danger');
        }
    } catch (error) {
        showMessage('Connection error', 'danger');
    }
}

async function showEditTaskModal(taskId) {
    try {
        // Load task details from API (includes activities)
        const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            showMessage('Error loading task details', 'danger');
            return;
        }
        
        const data = await response.json();
        const task = data.task;
        
        await loadProjectsForSelect();
        
        document.getElementById('editTaskId').value = task.id;
        document.getElementById('editTaskTitle').value = task.title;
        document.getElementById('editTaskDescription').value = task.description || '';
        document.getElementById('editTaskStatus').value = task.status;
        document.getElementById('editTaskPriority').value = task.priority;
        document.getElementById('editTaskProject').value = task.project_id || '';
        document.getElementById('editTaskProject').disabled = true; // Can't change project
        
        if (task.due_date) {
            const dueDate = new Date(task.due_date);
            const localDate = new Date(dueDate.getTime() - dueDate.getTimezoneOffset() * 60000);
            document.getElementById('editTaskDueDate').value = localDate.toISOString().slice(0, 16);
        } else {
            document.getElementById('editTaskDueDate').value = '';
        }
        
        // Load project members for assignee dropdown
        if (task.project_id) {
            await loadProjectMembersForTask(task.project_id);
        }
        
        // Display activities
        if (task.activities) {
            displayTaskActivities(task.activities);
        }
        
        const modal = new bootstrap.Modal(document.getElementById('editTaskModal'));
        modal.show();
    } catch (error) {
        console.error('Error loading task:', error);
        showMessage('Error loading task details', 'danger');
    }
}

async function updateTask() {
    const taskId = document.getElementById('editTaskId').value;
    const title = document.getElementById('editTaskTitle').value;
    const description = document.getElementById('editTaskDescription').value;
    const status = document.getElementById('editTaskStatus').value;
    const priority = document.getElementById('editTaskPriority').value;
    const dueDate = document.getElementById('editTaskDueDate').value;
    
    const taskData = {
        title,
        description,
        status,
        priority
        // Don't include project_id - task stays in its project
    };
    
    if (dueDate) {
        taskData.due_date = new Date(dueDate).toISOString();
    } else {
        taskData.due_date = null;
    }
    
    // Get assignee if selected
    const assigneeSelect = document.getElementById('editTaskAssignee');
    if (assigneeSelect && assigneeSelect.value) {
        taskData.assignee_id = parseInt(assigneeSelect.value);
    }
    
    try {
        const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify(taskData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('editTaskModal')).hide();
            showMessage('Task updated successfully!', 'success');
            
            // Reload appropriate view
            if (currentProjectId && document.getElementById('projectBoardSection').style.display !== 'none') {
                loadProjectBoard(currentProjectId);
            } else {
                loadMyTasks();
            }
            loadDashboard();
        } else {
            showMessage(data.error || 'Failed to update task', 'danger');
        }
    } catch (error) {
        showMessage('Connection error', 'danger');
    }
}

async function deleteTask(taskId) {
    if (!confirm('Are you sure you want to delete this task?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
            method: 'DELETE',
            credentials: 'include'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessage('Task deleted successfully!', 'success');
            
            // Reload appropriate view
            if (currentProjectId && document.getElementById('projectBoardSection').style.display !== 'none') {
                loadProjectBoard(currentProjectId);
            } else {
                loadMyTasks();
            }
            loadDashboard();
        } else {
            showMessage(data.error || 'Failed to delete task', 'danger');
        }
    } catch (error) {
        showMessage('Connection error', 'danger');
    }
}

// Project functions
async function loadProjects() {
    try {
        const response = await fetch(`${API_BASE}/projects`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            currentProjects = data.projects;
            displayProjects(currentProjects);
        }
    } catch (error) {
        console.error('Error loading projects:', error);
    }
}

async function loadProjectsForFilter() {
    await loadProjects();
    const select = document.getElementById('projectFilter');
    select.innerHTML = '<option value="">All Projects</option>';
    currentProjects.forEach(project => {
        const option = document.createElement('option');
        option.value = project.id;
        option.textContent = project.name;
        select.appendChild(option);
    });
}

async function loadProjectsForSelect() {
    await loadProjects();
    const selects = ['taskProject', 'editTaskProject'];
    selects.forEach(selectId => {
        const select = document.getElementById(selectId);
        select.innerHTML = '<option value="">No Project</option>';
        currentProjects.forEach(project => {
            const option = document.createElement('option');
            option.value = project.id;
            option.textContent = project.name;
            select.appendChild(option);
        });
    });
}

function displayProjects(projects) {
    const container = document.getElementById('projectsList');
    container.innerHTML = '';
    
    if (projects.length === 0) {
        container.innerHTML = '<div class="col-12"><div class="alert alert-info">No projects found. Create your first project!</div></div>';
        return;
    }
    
    projects.forEach(project => {
        const projectCard = createProjectCard(project);
        container.appendChild(projectCard);
    });
}

function createProjectCard(project) {
    const col = document.createElement('div');
    col.className = 'col-md-6 col-lg-4';
    
    col.innerHTML = `
        <div class="card project-card" style="cursor: pointer;" onclick="showProjectBoard(${project.id})">
            <div class="card-header">
                <h5 class="mb-0">${escapeHtml(project.name)}</h5>
            </div>
            <div class="card-body">
                <p class="card-text">${escapeHtml(project.description || 'No description')}</p>
                <p class="text-muted small">Tasks: ${project.task_count || 0} | Members: ${project.member_count || 1}</p>
                <div class="d-flex gap-2" onclick="event.stopPropagation()">
                    <button class="btn btn-sm btn-primary" onclick="showProjectBoard(${project.id})">
                        <i class="bi bi-kanban"></i> Board
                    </button>
                    <button class="btn btn-sm btn-info" onclick="showProjectDashboard(${project.id})">
                        <i class="bi bi-speedometer2"></i> Dashboard
                    </button>
                    <button class="btn btn-sm btn-danger" onclick="deleteProject(${project.id})">
                        <i class="bi bi-trash"></i> Delete
                    </button>
                </div>
            </div>
        </div>
    `;
    
    return col;
}

async function showCreateProjectModal() {
    const modal = new bootstrap.Modal(document.getElementById('createProjectModal'));
    document.getElementById('createProjectForm').reset();
    modal.show();
}

async function createProject() {
    const name = document.getElementById('projectName').value;
    const description = document.getElementById('projectDescription').value;
    
    try {
        const response = await fetch(`${API_BASE}/projects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ name, description })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('createProjectModal')).hide();
            showMessage('Project created successfully!', 'success');
            loadProjects();
        } else {
            showMessage(data.error || 'Failed to create project', 'danger');
        }
    } catch (error) {
        showMessage('Connection error', 'danger');
    }
}

async function deleteProject(projectId) {
    if (!confirm('Are you sure you want to delete this project? All tasks in this project will also be deleted.')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/projects/${projectId}`, {
            method: 'DELETE',
            credentials: 'include'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessage('Project deleted successfully!', 'success');
            loadProjects();
            loadTasks();
        } else {
            showMessage(data.error || 'Failed to delete project', 'danger');
        }
    } catch (error) {
        showMessage('Connection error', 'danger');
    }
}

// Notification functions
async function loadNotifications() {
    try {
        const response = await fetch(`${API_BASE}/notifications`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            displayNotifications(data.notifications);
        }
    } catch (error) {
        console.error('Error loading notifications:', error);
    }
}

function displayNotifications(notifications) {
    const container = document.getElementById('notificationsList');
    const unreadCount = notifications.filter(n => !n.is_read).length;
    
    const badge = document.getElementById('notificationBadge');
    if (unreadCount > 0) {
        badge.textContent = unreadCount;
        badge.style.display = 'inline';
    } else {
        badge.style.display = 'none';
    }
    
    if (notifications.length === 0) {
        container.innerHTML = '<a class="dropdown-item text-muted">No notifications</a>';
        return;
    }
    
    container.innerHTML = '';
    notifications.slice(0, 5).forEach(notification => {
        const item = document.createElement('a');
        item.className = `dropdown-item notification-item ${notification.is_read ? 'read' : 'unread'}`;
        item.href = '#';
        item.innerHTML = `
            <div class="d-flex justify-content-between">
                <span>${escapeHtml(notification.message)}</span>
                ${!notification.is_read ? '<span class="badge bg-primary">New</span>' : ''}
            </div>
            <small class="text-muted">${formatDate(new Date(notification.created_at))}</small>
        `;
        item.onclick = (e) => {
            e.preventDefault();
            markNotificationRead(notification.id);
        };
        container.appendChild(item);
    });
}

async function markNotificationRead(notificationId) {
    try {
        await fetch(`${API_BASE}/notifications/${notificationId}/read`, {
            method: 'PUT',
            credentials: 'include'
        });
        loadNotifications();
    } catch (error) {
        console.error('Error marking notification as read:', error);
    }
}

async function markAllNotificationsRead() {
    try {
        await fetch(`${API_BASE}/notifications/read-all`, {
            method: 'PUT',
            credentials: 'include'
        });
        loadNotifications();
    } catch (error) {
        console.error('Error marking all notifications as read:', error);
    }
}

// Utility functions
function showMessage(message, type) {
    const messageDiv = document.getElementById('authMessage');
    if (messageDiv) {
        messageDiv.innerHTML = `<div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${escapeHtml(message)}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>`;
        setTimeout(() => {
            messageDiv.innerHTML = '';
        }, 5000);
    } else {
        alert(message);
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(date) {
    if (!date) return '';
    return new Date(date).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function clearFilters() {
    document.getElementById('statusFilter').value = '';
    document.getElementById('priorityFilter').value = '';
    document.getElementById('projectFilter').value = '';
    loadTasks();
}

// ==================== KANBAN BOARD FUNCTIONS ====================

async function loadProjectBoard(projectId) {
    try {
        // Load project info
        const projectResponse = await fetch(`${API_BASE}/projects/${projectId}`, {
            credentials: 'include'
        });
        if (projectResponse.ok) {
            const projectData = await projectResponse.json();
            document.getElementById('projectBoardTitle').textContent = projectData.project.name;
            document.getElementById('projectBoardDescription').textContent = projectData.project.description || '';
        }
        
        // Load tasks
        const tasksResponse = await fetch(`${API_BASE}/projects/${projectId}/tasks`, {
            credentials: 'include'
        });
        
        if (tasksResponse.ok) {
            const data = await tasksResponse.json();
            displayKanbanBoard(data.tasks);
            
            // Join project room for real-time updates
            if (socket) {
                socket.emit('join_project', { project_id: projectId });
            }
        }
    } catch (error) {
        console.error('Error loading project board:', error);
        showMessage('Error loading project board', 'danger');
    }
}

function displayKanbanBoard(tasks) {
    // Clear columns
    document.getElementById('todoColumn').innerHTML = '';
    document.getElementById('inProgressColumn').innerHTML = '';
    document.getElementById('doneColumn').innerHTML = '';
    
    // Count tasks per status
    const counts = { todo: 0, in_progress: 0, done: 0 };
    
    tasks.forEach(task => {
        const status = task.status || 'todo';
        counts[status] = (counts[status] || 0) + 1;
        
        const taskCard = createKanbanTaskCard(task);
        
        if (status === 'todo') {
            document.getElementById('todoColumn').appendChild(taskCard);
        } else if (status === 'in_progress') {
            document.getElementById('inProgressColumn').appendChild(taskCard);
        } else if (status === 'done') {
            document.getElementById('doneColumn').appendChild(taskCard);
        }
    });
    
    // Update counts
    document.getElementById('todoCount').textContent = counts.todo || 0;
    document.getElementById('inProgressCount').textContent = counts.in_progress || 0;
    document.getElementById('doneCount').textContent = counts.done || 0;
}

function createKanbanTaskCard(task) {
    const card = document.createElement('div');
    card.className = `kanban-task-card priority-${task.priority || 'medium'}`;
    card.draggable = true;
    card.dataset.taskId = task.id;
    card.dataset.status = task.status;
    card.style.cursor = 'pointer';
    
    const dueDate = task.due_date ? new Date(task.due_date) : null;
    const isOverdue = dueDate && dueDate < new Date() && task.status !== 'done';
    const isDueToday = dueDate && new Date(dueDate.getFullYear(), dueDate.getMonth(), dueDate.getDate()).getTime() === 
                       new Date(new Date().getFullYear(), new Date().getMonth(), new Date().getDate()).getTime();
    
    // Get assignees (from multi-assignee or single assignee)
    const assignees = task.assignees && task.assignees.length > 0 ? task.assignees : 
                     (task.assignee ? [task.assignee] : []);
    
    // Priority label color
    const priorityColors = {
        'low': 'bg-secondary',
        'medium': 'bg-info',
        'high': 'bg-warning',
        'urgent': 'bg-danger'
    };
    
    card.innerHTML = `
        <div class="kanban-task-header">
            <h6 class="kanban-task-title">${escapeHtml(task.title)}</h6>
        </div>
        ${task.description ? `
            <div class="kanban-task-description">
                <i class="bi bi-file-text"></i>
                <span class="small text-muted">${escapeHtml(task.description.substring(0, 80))}${task.description.length > 80 ? '...' : ''}</span>
            </div>
        ` : ''}
        <div class="kanban-task-labels mb-2">
            <span class="badge ${priorityColors[task.priority] || 'bg-info'} priority-badge">${task.priority || 'medium'}</span>
            ${task.status ? `<span class="badge bg-secondary">${task.status.replace('_', ' ')}</span>` : ''}
        </div>
        <div class="kanban-task-footer">
            <div class="d-flex align-items-center gap-2">
                ${dueDate ? `
                    <small class="text-muted ${isOverdue ? 'text-danger fw-bold' : isDueToday ? 'text-warning fw-bold' : ''}">
                        <i class="bi bi-calendar${isOverdue ? '-x' : ''}"></i> ${formatDate(dueDate)}
                    </small>
                ` : ''}
            </div>
            <div class="kanban-task-assignees">
                ${assignees.length > 0 ? 
                    assignees.slice(0, 3).map(a => {
                        const name = a.username || a.email || 'U';
                        const initial = name.charAt(0).toUpperCase();
                        return `<div class="kanban-task-assignee-avatar" title="${escapeHtml(name)}">
                            ${initial}
                        </div>`;
                    }).join('') : 
                    '<div class="kanban-task-assignee-avatar bg-secondary" title="Unassigned">?</div>'
                }
                ${assignees.length > 3 ? `<div class="kanban-task-assignee-avatar bg-secondary" title="+${assignees.length - 3} more">+${assignees.length - 3}</div>` : ''}
            </div>
        </div>
    `;
    
    // Click to open detail modal
    card.addEventListener('click', (e) => {
        // Don't open modal if clicking on drag handle or buttons
        if (e.target.closest('.kanban-task-assignees') || e.target.closest('.kanban-task-labels')) {
            return;
        }
        showTaskDetailModal(task.id);
    });
    
    // Drag event handlers
    card.addEventListener('dragstart', handleDragStart);
    card.addEventListener('dragend', handleDragEnd);
    
    return card;
}

function handleDragStart(e) {
    draggedTask = e.target;
    e.target.classList.add('dragging');
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/html', e.target.outerHTML);
}

function handleDragEnd(e) {
    e.target.classList.remove('dragging');
    draggedTask = null;
}

function allowDrop(e) {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
}

function handleDrop(e) {
    e.preventDefault();
    
    if (!draggedTask) return;
    
    const taskId = parseInt(draggedTask.dataset.taskId);
    const newStatus = e.currentTarget.closest('.kanban-column').dataset.status;
    const oldStatus = draggedTask.dataset.status;
    
    if (newStatus === oldStatus) return;
    
    // Move task visually
    const newColumn = e.currentTarget;
    newColumn.appendChild(draggedTask);
    draggedTask.dataset.status = newStatus;
    
    // Update via API
    moveTaskStatus(taskId, newStatus);
}

async function moveTaskStatus(taskId, newStatus) {
    try {
        const response = await fetch(`${API_BASE}/tasks/${taskId}/move`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ status: newStatus })
        });
        
        if (!response.ok) {
            const data = await response.json();
            showMessage(data.error || 'Failed to move task', 'danger');
            // Reload board on error
            if (currentProjectId) {
                loadProjectBoard(currentProjectId);
            }
        }
    } catch (error) {
        console.error('Error moving task:', error);
        showMessage('Error moving task', 'danger');
        // Reload board on error
        if (currentProjectId) {
            loadProjectBoard(currentProjectId);
        }
    }
}

function openProjectBoard() {
    if (currentProjectId) {
        showProjectBoard(currentProjectId);
    }
}

// ==================== MY TASKS FUNCTIONS ====================

async function loadMyTasks() {
    try {
        const filter = document.getElementById('myTasksFilter')?.value || 'all';
        const status = document.getElementById('myTasksStatusFilter')?.value || '';
        
        let url = `${API_BASE}/tasks?my_tasks=true`;
        if (status) url += `&status=${status}`;
        
        const response = await fetch(url, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            displayMyTasks(data.tasks, filter);
        }
    } catch (error) {
        console.error('Error loading my tasks:', error);
        showMessage('Error loading tasks', 'danger');
    }
}

function displayMyTasks(tasks, filter) {
    const container = document.getElementById('myTasksList');
    container.innerHTML = '';
    
    // Filter tasks
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    const weekFromNow = new Date(today);
    weekFromNow.setDate(weekFromNow.getDate() + 7);
    
    let filteredTasks = tasks;
    
    if (filter === 'overdue') {
        filteredTasks = tasks.filter(t => {
            if (!t.due_date || t.status === 'done') return false;
            return new Date(t.due_date) < now;
        });
    } else if (filter === 'due_today') {
        filteredTasks = tasks.filter(t => {
            if (!t.due_date) return false;
            const due = new Date(t.due_date);
            return due >= today && due < tomorrow;
        });
    } else if (filter === 'due_soon') {
        filteredTasks = tasks.filter(t => {
            if (!t.due_date || t.status === 'done') return false;
            const due = new Date(t.due_date);
            return due >= tomorrow && due <= weekFromNow;
        });
    } else if (filter === 'completed') {
        filteredTasks = tasks.filter(t => t.status === 'done');
    }
    
    // Group by due date
    const grouped = groupTasksByDueDate(filteredTasks);
    
    // Display grouped tasks
    Object.keys(grouped).sort().forEach(dateKey => {
        const groupDiv = document.createElement('div');
        groupDiv.className = 'my-task-group';
        
        const header = document.createElement('div');
        header.className = 'my-task-group-header';
        header.textContent = dateKey;
        groupDiv.appendChild(header);
        
        grouped[dateKey].forEach(task => {
            const taskItem = createMyTaskItem(task);
            groupDiv.appendChild(taskItem);
        });
        
        container.appendChild(groupDiv);
    });
    
    if (filteredTasks.length === 0) {
        container.innerHTML = '<div class="alert alert-info">No tasks found</div>';
    }
}

function groupTasksByDueDate(tasks) {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    const groups = {
        'Overdue': [],
        'Today': [],
        'Tomorrow': [],
        'This Week': [],
        'Later': [],
        'No Due Date': []
    };
    
    tasks.forEach(task => {
        if (!task.due_date) {
            groups['No Due Date'].push(task);
            return;
        }
        
        const due = new Date(task.due_date);
        const dueDate = new Date(due.getFullYear(), due.getMonth(), due.getDate());
        
        if (dueDate < today && task.status !== 'done') {
            groups['Overdue'].push(task);
        } else if (dueDate.getTime() === today.getTime()) {
            groups['Today'].push(task);
        } else if (dueDate.getTime() === tomorrow.getTime()) {
            groups['Tomorrow'].push(task);
        } else if (dueDate <= new Date(today.getTime() + 7 * 24 * 60 * 60 * 1000)) {
            groups['This Week'].push(task);
        } else {
            groups['Later'].push(task);
        }
    });
    
    // Remove empty groups
    Object.keys(groups).forEach(key => {
        if (groups[key].length === 0) {
            delete groups[key];
        }
    });
    
    return groups;
}

function createMyTaskItem(task) {
    const item = document.createElement('div');
    const dueDate = task.due_date ? new Date(task.due_date) : null;
    const isOverdue = dueDate && dueDate < new Date() && task.status !== 'done';
    const isToday = dueDate && new Date(dueDate.getFullYear(), dueDate.getMonth(), dueDate.getDate()).getTime() === new Date(new Date().getFullYear(), new Date().getMonth(), new Date().getDate()).getTime();
    
    let className = 'my-task-item';
    if (task.status === 'done') {
        className += ' completed';
    } else if (isOverdue) {
        className += ' overdue';
    } else if (isToday) {
        className += ' due-today';
    }
    
    item.className = className;
    item.onclick = () => showTaskDetailModal(task.id);
    
    item.innerHTML = `
        <div class="d-flex justify-content-between align-items-start">
            <div class="flex-grow-1">
                <h6 class="mb-1">${escapeHtml(task.title)}</h6>
                ${task.description ? `<p class="small text-muted mb-2">${escapeHtml(task.description.substring(0, 150))}${task.description.length > 150 ? '...' : ''}</p>` : ''}
                <div class="d-flex gap-2 align-items-center">
                    <span class="badge task-status-badge status-${task.status}">${task.status.replace('_', ' ')}</span>
                    <span class="badge priority-badge priority-${task.priority}">${task.priority}</span>
                    ${dueDate ? `<small class="text-muted"><i class="bi bi-calendar"></i> ${formatDate(dueDate)}</small>` : ''}
                </div>
            </div>
            <div class="kanban-task-assignees">
                ${task.assignees && task.assignees.length > 0 ? 
                    task.assignees.map(a => 
                        `<div class="kanban-task-assignee-avatar" title="${escapeHtml(a.username || a.email)}">
                            ${(a.username || a.email || 'U').charAt(0).toUpperCase()}
                        </div>`
                    ).join('') : ''
                }
            </div>
        </div>
    `;
    
    return item;
}

// ==================== PROJECT DASHBOARD FUNCTIONS ====================

async function loadProjectDashboard(projectId) {
    try {
        // Load project info
        const projectResponse = await fetch(`${API_BASE}/projects/${projectId}`, {
            credentials: 'include'
        });
        if (projectResponse.ok) {
            const projectData = await projectResponse.json();
            const project = projectData.project;
            const titleEl = document.getElementById('projectDashboardTitle');
            const descEl = document.getElementById('projectDashboardDescription');
            if (titleEl) titleEl.textContent = project.name;
            if (descEl) {
                descEl.textContent = project.description || '';
                // Add visibility badge
                if (project.visibility) {
                    const visibilityBadge = project.visibility === 'public' 
                        ? '<span class="badge bg-success ms-2">Public</span>'
                        : '<span class="badge bg-secondary ms-2">Private</span>';
                    descEl.innerHTML = (project.description || '') + visibilityBadge;
                }
            }
        }
        
        // Load stats (includes progress)
        const statsResponse = await fetch(`${API_BASE}/projects/${projectId}/stats`, {
            credentials: 'include'
        });
        
        if (statsResponse.ok) {
            const data = await statsResponse.json();
            // Include progress from project if available
            if (projectResponse.ok) {
                const projectData = await projectResponse.json();
                if (projectData.project.progress) {
                    data.stats.progress = projectData.project.progress;
                }
            }
            displayProjectStats(data.stats);
        }
    } catch (error) {
        console.error('Error loading project dashboard:', error);
        showMessage('Error loading project dashboard', 'danger');
    }
}

function displayProjectStats(stats) {
    const container = document.getElementById('projectStats');
    
    // Get progress from stats or calculate
    const progress = stats.progress || {
        total: stats.total_tasks || 0,
        done: stats.completed || 0,
        in_progress: stats.in_progress || 0,
        todo: (stats.total_tasks || 0) - (stats.completed || 0) - (stats.in_progress || 0),
        done_percent: 0,
        in_progress_percent: 0,
        todo_percent: 0
    };
    
    if (progress.total > 0) {
        progress.done_percent = Math.round((progress.done / progress.total) * 100);
        progress.in_progress_percent = Math.round((progress.in_progress / progress.total) * 100);
        progress.todo_percent = Math.round((progress.todo / progress.total) * 100);
    }
    
    container.innerHTML = `
        <!-- Progress Bar -->
        <div class="col-12 mb-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title mb-3">Project Progress</h5>
                    <div class="progress mb-2" style="height: 30px;">
                        <div class="progress-bar bg-success" role="progressbar" 
                             style="width: ${progress.done_percent}%" 
                             aria-valuenow="${progress.done_percent}" 
                             aria-valuemin="0" 
                             aria-valuemax="100">
                            ${progress.done_percent}% Done
                        </div>
                        <div class="progress-bar bg-warning" role="progressbar" 
                             style="width: ${progress.in_progress_percent}%" 
                             aria-valuenow="${progress.in_progress_percent}" 
                             aria-valuemin="0" 
                             aria-valuemax="100">
                            ${progress.in_progress_percent}% In Progress
                        </div>
                        <div class="progress-bar bg-secondary" role="progressbar" 
                             style="width: ${progress.todo_percent}%" 
                             aria-valuenow="${progress.todo_percent}" 
                             aria-valuemin="0" 
                             aria-valuemax="100">
                            ${progress.todo_percent}% To Do
                        </div>
                    </div>
                    <div class="d-flex justify-content-between small text-muted mt-2">
                        <span><i class="bi bi-check-circle text-success"></i> ${progress.done} Done</span>
                        <span><i class="bi bi-arrow-repeat text-warning"></i> ${progress.in_progress} In Progress</span>
                        <span><i class="bi bi-circle text-secondary"></i> ${progress.todo} To Do</span>
                        <span><strong>Total: ${progress.total} tasks</strong></span>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Stats Cards -->
        <div class="col-md-3">
            <div class="card text-white bg-info">
                <div class="card-body">
                    <h5 class="card-title">Total Tasks</h5>
                    <h2>${stats.total_tasks || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-warning">
                <div class="card-body">
                    <h5 class="card-title">In Progress</h5>
                    <h2>${stats.in_progress || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-success">
                <div class="card-body">
                    <h5 class="card-title">Completed</h5>
                    <h2>${stats.completed || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-danger">
                <div class="card-body">
                    <h5 class="card-title">Overdue</h5>
                    <h2>${stats.overdue || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-3 mt-3">
            <div class="card text-white bg-primary">
                <div class="card-body">
                    <h5 class="card-title">Due Soon</h5>
                    <h2>${stats.due_soon || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-3 mt-3">
            <div class="card text-white bg-secondary">
                <div class="card-body">
                    <h5 class="card-title">My Tasks</h5>
                    <h2>${stats.my_tasks || 0}</h2>
                </div>
            </div>
        </div>
    `;
}

// ==================== TASK DETAIL MODAL ====================

async function showTaskDetailModal(taskId) {
    try {
        // Always fetch from API to get full details including activities
        const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            showMessage('Error loading task details', 'danger');
            return;
        }
        
        const data = await response.json();
        const task = data.task;
        
        // Populate modal - check if elements exist
        const editTaskId = document.getElementById('editTaskId');
        const editTaskTitle = document.getElementById('editTaskTitle');
        const editTaskDescription = document.getElementById('editTaskDescription');
        const editTaskStatus = document.getElementById('editTaskStatus');
        const editTaskPriority = document.getElementById('editTaskPriority');
        const editTaskDueDate = document.getElementById('editTaskDueDate');
        const editTaskProject = document.getElementById('editTaskProject');
        
        if (editTaskId) editTaskId.value = task.id;
        if (editTaskTitle) editTaskTitle.value = task.title;
        if (editTaskDescription) editTaskDescription.value = task.description || '';
        if (editTaskStatus) editTaskStatus.value = task.status;
        if (editTaskPriority) editTaskPriority.value = task.priority;
        
        if (task.due_date) {
            const dueDate = new Date(task.due_date);
            const localDate = new Date(dueDate.getTime() - dueDate.getTimezoneOffset() * 60000);
            if (editTaskDueDate) editTaskDueDate.value = localDate.toISOString().slice(0, 16);
        } else {
            if (editTaskDueDate) editTaskDueDate.value = '';
        }
        
        // Load project members for assignee dropdown
        if (task.project_id) {
            await loadProjectMembersForTask(task.project_id);
            if (editTaskProject) {
                editTaskProject.value = task.project_id;
                editTaskProject.disabled = true;
            }
        }
        
        // Set current assignee
        const assigneeSelect = document.getElementById('editTaskAssignee');
        if (assigneeSelect) {
            if (task.assignee_id) {
                assigneeSelect.value = task.assignee_id;
            } else if (task.assignees && task.assignees.length > 0) {
                assigneeSelect.value = task.assignees[0].user_id || task.assignees[0].id;
            } else {
                assigneeSelect.value = '';
            }
        }
        
        // Display activities if available
        if (task.activities) {
            displayTaskActivities(task.activities);
        }
        
        const modalElement = document.getElementById('editTaskModal');
        if (modalElement) {
            const modal = new bootstrap.Modal(modalElement);
            modal.show();
        }
    } catch (error) {
        console.error('Error loading task:', error);
        showMessage('Error loading task details', 'danger');
    }
}

async function loadProjectMembersForTask(projectId) {
    try {
        const response = await fetch(`${API_BASE}/projects/${projectId}/members`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            const container = document.getElementById('taskAssigneeContainer');
            const select = document.getElementById('editTaskAssignee');
            
            if (container) {
                container.style.display = 'block';
            }
            
            if (select) {
                select.innerHTML = '<option value="">Unassigned</option>';
                
                if (data.creator) {
                    const option = document.createElement('option');
                    option.value = data.creator.id;
                    option.textContent = `${data.creator.username || data.creator.email} (Creator)`;
                    select.appendChild(option);
                }
                
                if (data.members) {
                    data.members.forEach(member => {
                        const option = document.createElement('option');
                        option.value = member.user_id;
                        option.textContent = member.user?.username || member.user?.email || `User ${member.user_id}`;
                        select.appendChild(option);
                    });
                }
            }
        }
    } catch (error) {
        console.error('Error loading project members:', error);
    }
}

function displayTaskActivities(activities) {
    const container = document.getElementById('taskActivities');
    if (!container) {
        // Add activities section to modal if it doesn't exist
        const modalBody = document.querySelector('#editTaskModal .modal-body');
        const activitiesDiv = document.createElement('div');
        activitiesDiv.className = 'mt-4';
        activitiesDiv.id = 'taskActivities';
        activitiesDiv.innerHTML = '<h6>Activity Log</h6><div id="activitiesList"></div>';
        modalBody.appendChild(activitiesDiv);
    }
    
    const list = document.getElementById('activitiesList');
    list.innerHTML = '';
    
    if (activities.length === 0) {
        list.innerHTML = '<p class="text-muted small">No activities yet</p>';
        return;
    }
    
    activities.forEach(activity => {
        const item = document.createElement('div');
        item.className = 'small mb-2 p-2 bg-light rounded';
        item.innerHTML = `
            <strong>${activity.user?.username || 'System'}</strong> ${activity.action}
            <br><small class="text-muted">${formatDate(new Date(activity.created_at))}</small>
        `;
        list.appendChild(item);
    });
}

