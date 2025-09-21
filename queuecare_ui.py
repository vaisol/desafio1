"""
Brazilian Healthcare Queue Visualization with Pygame
===================================================

Features:
1. Human avatar representation for patients
2. Smart queue distribution (shortest wait time)
3. Brazilian healthcare exams with Portuguese names
"""

import pygame
import sys
import threading
import time
import math
import queue
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from queuecore import *


# Colors
COLORS = {
    'background': (248, 249, 250),
    'primary': (0, 123, 255),
    'success': (40, 167, 69),
    'warning': (255, 193, 7),
    'danger': (220, 53, 69),
    'info': (23, 162, 184),
    'light': (255, 255, 255),
    'dark': (52, 58, 64),
    'nurse': (138, 43, 226),
    'md': (30, 144, 255),
    'technician': (255, 140, 0),
    'manual': (255, 165, 0)  # Bright orange for manually added patients
}

EXAM_COLORS = {
    ExamType.EXAMES_LABORATORIAIS: (220, 20, 60),
    ExamType.AUDIOMETRIA: (75, 0, 130),
    ExamType.CONSULTA_OCUPACIONAL: (0, 128, 0),
    ExamType.CONSULTA_OFTALMOLOGICA: (255, 140, 0),
    ExamType.ELETROCARDIOGRAMA: (255, 0, 0),
    ExamType.ELETROENCEFALOGRAMA: (128, 0, 128),
    ExamType.ESPIROMETRIA: (0, 191, 255),
    ExamType.RX: (105, 105, 105),
    ExamType.TESTE_ERGOMETRICO: (255, 69, 0),
    ExamType.TVI_ACUIDADE_VISUAL: (50, 205, 50)
}


def draw_human_avatar(surface, x, y, size, color, priority=1, animate=False):
    """Draw a stylized human avatar with a priority-colored background."""

    # 1. Determine background color based on priority
    background_color = None
    if priority >= 5:
        background_color = COLORS['light']
    elif priority == 4:
        background_color = COLORS['danger']
    elif priority == 3:
        background_color = COLORS['warning']
    else:  # Priority 1 and 2
        background_color = COLORS['success']

    avatar_rect = pygame.Rect(x - size // 2, y - size // 2, size, size)

    # 2. Draw the background color
    if background_color:
        pygame.draw.rect(surface, background_color, avatar_rect, border_radius=int(size * 0.2))

    # 3. Draw the stylized avatar itself using the provided color
    # Head
    head_radius = int(size * 0.2)
    head_center = (x, y - int(size * 0.15))
    pygame.draw.circle(surface, color, head_center, head_radius)

    # Body
    body_width = int(size * 0.6)
    body_height = int(size * 0.4)
    body_rect = pygame.Rect(x - body_width // 2, y + int(size*0.05), body_width, body_height)
    pygame.draw.rect(surface, color, body_rect, border_radius=int(size * 0.1))


class SmartQueueDistributor:
    """Smart queue distribution system - assigns patients to shortest wait time"""
    
    def __init__(self):
        self.exam_queues: Dict[str, ExamQueue] = {}
        self.exam_rooms: Dict[str, ExamRoom] = {}
    
    def add_exam_queue(self, queue: ExamQueue):
        """Add exam queue"""
        self.exam_queues[queue.queue_id] = queue
    
    def add_exam_room(self, room: ExamRoom):
        """Add exam room"""
        self.exam_rooms[room.room_id] = room
    
    def find_best_queue_for_patient(self, patient: Patient) -> Optional[str]:
        """Find queue with shortest wait time for patient's exam type"""
        print(f"🔍 Find best queue for patient: {patient.name} (ID: {patient.patient_id}) with exam: {patient.exam_type}")
        compatible_queues = []

        for queue_id, queue in self.exam_queues.items():
            print(f"  - Checking queue: {queue_id}, exam_types: {queue.exam_types}")
            if patient.exam_type in queue.exam_types:
                wait_time = queue.get_estimated_wait_time()
                compatible_queues.append((queue_id, wait_time))
                print(f"    ✅ Compatible! Wait time: {wait_time}")

        if not compatible_queues:
            print(f"❌ No compatible queues found for exam type: {patient.exam_type}")
            return None

        # Sort by wait time (shortest first)
        compatible_queues.sort(key=lambda x: x[1])
        print(f"📋 Compatible queues: {compatible_queues}")
        return compatible_queues[0][0]
    
    def assign_patient_to_best_queue(self, patient: Patient) -> bool:
        """Assign patient to the queue with shortest wait time"""
        try:
            print(f"🔍 Assign patient to best queue: {patient.name} (ID: {patient.patient_id}) for exam: {patient.exam_type}")
            print(f"🔍 Available queues: {list(self.exam_queues.keys())}")
            print(f"🔍 Queue details:")

            for queue_id, queue in self.exam_queues.items():
                print(f"   - {queue_id}: {queue.exam_types} (patients: {len(queue.patients)})")

            best_queue_id = self.find_best_queue_for_patient(patient)
            print(f"📋 Best queue found: {best_queue_id}")

            if best_queue_id and best_queue_id in self.exam_queues:
                queue = self.exam_queues[best_queue_id]
                print(f"📋 Target queue exam_types: {queue.exam_types}")
                print(f"📋 Patient exam_type: {patient.exam_type}")
                print(f"📋 Queue capacity: {len(queue.patients)}/{queue.max_capacity}")

                # Double-check compatibility
                if patient.exam_type not in queue.exam_types:
                    print(f"❌ Patient exam_type {patient.exam_type} not compatible with queue {queue.exam_types}")
                    return False

                result = queue.add_patient(patient)
                print(f"✅ Queue add result: {result}")
                if result:
                    print(f"✅ Patient successfully added to queue {best_queue_id}")
                else:
                    print(f"❌ Failed to add patient to queue {best_queue_id}")
                return result
            else:
                print(f"❌ No suitable queue found")
                print(f"❌ Available queue exam_types:")
                for queue_id, queue in self.exam_queues.items():
                    print(f"   - {queue_id}: {queue.exam_types}")
                return False

        except Exception as e:
            print(f"❌ Exception in assign_patient_to_best_queue: {e}")
            print(f"❌ Patient details: name={patient.name}, exam_type={patient.exam_type}, exams_list={patient.exams_list}")
            import traceback
            print(f"❌ Traceback: {traceback.format_exc()}")
            return False


class BrazilianHealthcarePygameDisplay:
    """Pygame display for Brazilian healthcare queue system"""
    
    def __init__(self, queue_manager, simulator, width=1400, height=880):
        self.queue_manager = queue_manager
        self.simulator = simulator
        self.width = width
        self.height = height
        
        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Sistema de Filas - Saúde Ocupacional")
        
        # Fonts
        self.font = pygame.font.Font(None, 18)
        self.small_font = pygame.font.Font(None, 14)
        self.micro_font = pygame.font.Font(None, 12)
        self.title_font = pygame.font.Font(None, 24)
        self.large_font = pygame.font.Font(None, 32)
        
        # Clock
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Layout
        self.header_height = 78
        self.sidebar_width = 300
        self.queue_panel_width = (width - self.sidebar_width) // 2

        # Buttons (shifted left and resized)
        self.add_patient_button = pygame.Rect(self.width - 652, self.height - 62, 120, 40)
        self.simulate_button = pygame.Rect(self.width - 522, self.height - 62, 100, 40)
        self.reset_button = pygame.Rect(self.width - 412, self.height - 62, 100, 40)

        self.focused_element_index = -1  # -1 = no focus, 0-3 = input fields, 4-13 = checkboxes, 14-15 = buttons
        self.form_data = {"Nome": "", "Empresa": "", "Idade": "", "Função": ""}
        self.form_input_rects = []
        self.form_checked_exams = {exam: False for exam in ExamType}
        self.form_checkbox_rects = {}
        self.form_active = False
    
    def draw_header(self):
        """Draw header with system info"""
        header_rect = pygame.Rect(0, 0, self.width, self.header_height)
        pygame.draw.rect(self.screen, COLORS['primary'], header_rect)
        
        # Title
        title_text = self.large_font.render("Sistema de Filas - Saúde Ocupacional", True, COLORS['light'])
        title_rect = title_text.get_rect(center=(self.width // 2, 25))
        self.screen.blit(title_text, title_rect)
        
        # Current time
        current_time = datetime.now().strftime("%H:%M:%S - %d/%m/%Y")
        time_text = self.font.render(current_time, True, COLORS['light'])
        self.screen.blit(time_text, (10, 50))
        
        # System stats
        total_waiting = sum(len(queue.patients) for queue in self.queue_manager.exam_queues.values())
        active_patients = len(self.queue_manager.active_patients)
        stats_text = self.font.render(f"Aguardando: {total_waiting} | Atendendo: {active_patients}", 
                                     True, COLORS['light'])
        self.screen.blit(stats_text, (self.width - 300, 50))
    
    def draw_rooms_panel(self):
        """Draw exam rooms panel"""
        panel_rect = pygame.Rect(0, self.header_height, self.sidebar_width, 
                                self.height - self.header_height)
        pygame.draw.rect(self.screen, COLORS['light'], panel_rect)
        pygame.draw.rect(self.screen, COLORS['dark'], panel_rect, 2)
        
        # Panel title
        title_text = self.title_font.render("Salas de Exame", True, COLORS['dark'])
        self.screen.blit(title_text, (10, self.header_height + 10))
        
        # Draw rooms
        y_offset = self.header_height + 40
        room_height = 68
        
        for i, (room_id, room) in enumerate(self.queue_manager.exam_rooms.items()):
            room_y = y_offset + i * (room_height + 5)
            room_rect = pygame.Rect(10, room_y, self.sidebar_width - 20, room_height)
            
            # Room background
            bg_color = COLORS['danger'] if room.is_occupied else COLORS['success']
            pygame.draw.rect(self.screen, bg_color, room_rect)
            pygame.draw.rect(self.screen, COLORS['dark'], room_rect, 1)
            
            # Room info
            room_text = self.font.render(room_id, True, COLORS['light'])
            self.screen.blit(room_text, (room_rect.x + 5, room_rect.y + 5))
            
            # Exam type
            if room.exam_types:
                exam_name = EXAM_NAMES.get(room.exam_types[0], "Exame")
                exam_text = self.small_font.render(exam_name[:20], True, COLORS['light'])
                self.screen.blit(exam_text, (room_rect.x + 5, room_rect.y + 25))
            
            # Staff info
            if room.assigned_staff:
                staff = room.assigned_staff
                staff_text = self.small_font.render(f"{staff.name}", True, COLORS['light'])
                self.screen.blit(staff_text, (room_rect.x + 5, room_rect.y + 40))
                
                status = "OCUPADO" if room.is_occupied else "LIVRE"
                status_text = self.small_font.render(status, True, COLORS['light'])
                self.screen.blit(status_text, (room_rect.x + 5, room_rect.y + 55))
            
            # Current patient
            if room.current_patient:
                patient_text = self.small_font.render(f"Paciente: {room.current_patient}", 
                                                     True, COLORS['light'])
                self.screen.blit(patient_text, (room_rect.x + 120, room_rect.y + 25))
                
                if room.service_end_time:
                    remaining = (room.service_end_time - datetime.now()).total_seconds()
                    # Don't show negative values
                    if remaining <= 0:
                        remaining = 0
                    time_text = self.small_font.render(f"{remaining:.0f}seg", True, COLORS['light'])
                    self.screen.blit(time_text, (room_rect.x + 120, room_rect.y + 40))
    
    def draw_queues_panel(self):
        """Draw exam queues with human avatars"""
        panel_rect = pygame.Rect(self.sidebar_width, self.header_height, 
                                self.width - self.sidebar_width, self.height - self.header_height)
        pygame.draw.rect(self.screen, COLORS['background'], panel_rect)
        pygame.draw.rect(self.screen, COLORS['dark'], panel_rect, 2)
        
        # Panel title
        title_text = self.title_font.render("Filas de Exames", True, COLORS['dark'])
        self.screen.blit(title_text, (self.sidebar_width + 10, self.header_height + 10))
        
        # Draw queues in grid
        queue_width = 280
        queue_height = 198
        cols = (self.width - self.sidebar_width - 20) // (queue_width + 10)
        
        queue_items = list(self.queue_manager.exam_queues.items())
        
        for i, (queue_id, queue) in enumerate(queue_items):
            row = i // cols
            col = i % cols
            
            queue_x = self.sidebar_width + 10 + col * (queue_width + 10)
            queue_y = self.header_height + 50 + row * (queue_height + 10)
            
            queue_rect = pygame.Rect(queue_x, queue_y, queue_width, queue_height)
            
            # Queue background
            pygame.draw.rect(self.screen, COLORS['light'], queue_rect)
            pygame.draw.rect(self.screen, COLORS['dark'], queue_rect, 2)
            
            # Queue header
            if queue.exam_types:
                exam_name = EXAM_NAMES.get(queue.exam_types[0], "Exame")
                header_text = self.font.render(f"{exam_name} ({len(queue.patients)})", True, COLORS['dark'])
                self.screen.blit(header_text, (queue_rect.x + 5, queue_rect.y + 5))
                
                # Wait time
                wait_time = queue.get_estimated_wait_time()
                wait_text = self.small_font.render(f"Tempo estimado: {wait_time:.0f}seg", True, COLORS['info'])
                self.screen.blit(wait_text, (queue_rect.x + 5, queue_rect.y + 25))
            
            # Draw patients as human avatars
            avatar_size = 58
            avatars_per_row = (queue_width - 20) // (avatar_size + 10)
            
            for j, patient in enumerate(queue.patients[:15]):  # Show max 15 patients
                avatar_row = j // avatars_per_row
                avatar_col = j % avatars_per_row
                
                avatar_x = queue_rect.x + 10 + avatar_col * (avatar_size + 10) + avatar_size // 2
                avatar_y = queue_rect.y + 50 + avatar_row * (avatar_size + 13) + avatar_size // 2
                
                # Avatar color based on exam type or manual status
                if patient.is_manual:
                    avatar_color = COLORS['manual']  # Bright orange for manually added patients
                else:
                    avatar_color = EXAM_COLORS.get(patient.exam_type, COLORS['info'])

                # Individual wait time based on queue position
                patient_position = j + 1  # Position in queue (1-based)
                estimated_wait = queue.get_individual_wait_time(patient.patient_id)

                # Check for animation trigger
                should_animate = (j == 0 and estimated_wait <= 15)

                # Draw human avatar
                draw_human_avatar(self.screen, avatar_x, avatar_y, avatar_size,
                                avatar_color, patient.priority_level, animate=should_animate)

                # Draw patient ID/name label
                patient_label = patient.name if patient.name else patient.patient_id
                label_text = self.micro_font.render(patient_label, True, COLORS['dark'])
                label_rect = label_text.get_rect(center=(avatar_x, avatar_y + avatar_size // 2))
                self.screen.blit(label_text, label_rect)

                # For first patient, show countdown with special formatting
                if patient_position == 1 and queue.first_patient_service_start:
                    # Show countdown in green with special indicator
                    wait_text = self.small_font.render(f"⏱{estimated_wait:.0f}s", True, COLORS['success'])
                elif patient_position == 1:
                    # First patient but service not started yet
                    wait_text = self.small_font.render(f"▶{estimated_wait:.0f}s", True, COLORS['warning'])
                else:
                    # Other patients show cumulative wait time
                    wait_text = self.small_font.render(f"{estimated_wait:.0f}s", True, COLORS['info'])

                wait_rect = wait_text.get_rect(center=(avatar_x, avatar_y + avatar_size + 13))
                self.screen.blit(wait_text, wait_rect)
                
    
    def handle_events(self):
        """Handle pygame events, including form interaction."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if self.form_active:
                self.handle_form_events(event)
            else:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.simulate_button.collidepoint(event.pos):
                        self.queue_manager.action_queue.put('simulate_burst')
                    elif self.reset_button.collidepoint(event.pos):
                        self.queue_manager.action_queue.put('reset_system')
                    elif not self.simulator.running:
                        if self.add_patient_button.collidepoint(event.pos):
                            self.form_active = True
                            self.focused_element_index = 0  # Start with first input field

    def handle_form_events(self, event):
        """Handle events specifically for the patient form."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Reset focus
            self.focused_element_index = -1

            # Check for input field activation
            for i, rect in enumerate(self.form_input_rects):
                if rect.collidepoint(event.pos):
                    self.focused_element_index = i
                    break

            # Check for checkbox activation
            for i, (exam, rect) in enumerate(self.form_checkbox_rects.items()):
                if rect.collidepoint(event.pos):
                    self.focused_element_index = 4 + i
                    # Toggle checkbox
                    self.form_checked_exams[exam] = not self.form_checked_exams[exam]
                    break

            # Check for submit/cancel buttons
            if self.form_submit_button and self.form_submit_button.collidepoint(event.pos):
                self.focused_element_index = 14  # Submit button
                self.submit_patient_form()
            elif self.form_cancel_button and self.form_cancel_button.collidepoint(event.pos):
                self.focused_element_index = 15  # Cancel button
                self.reset_form_state()

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.reset_form_state()
            elif event.key == pygame.K_TAB:
                # Tab navigation - cycle through all elements
                if self.focused_element_index == -1:
                    self.focused_element_index = 0  # Start with first input
                else:
                    # Move to next element (wrap around at the end)
                    self.focused_element_index = (self.focused_element_index + 1) % 16
            elif event.key in [pygame.K_RETURN]:
                # Handle actions for focused element (only Enter, not Space)
                if self.focused_element_index >= 4 and self.focused_element_index <= 13:
                    # Toggle checkbox
                    checkbox_index = self.focused_element_index - 4
                    exam_list = list(self.form_checkbox_rects.keys())
                    if checkbox_index < len(exam_list):
                        exam = exam_list[checkbox_index]
                        self.form_checked_exams[exam] = not self.form_checked_exams[exam]
                elif self.focused_element_index == 14:  # Submit button
                    self.submit_patient_form()
                elif self.focused_element_index == 15:  # Cancel button
                    self.reset_form_state()

            elif self.focused_element_index >= 0 and self.focused_element_index <= 3:
                # Handle text input for input fields (including space)
                input_index = self.focused_element_index
                active_key = list(self.form_data.keys())[input_index]

                if event.key == pygame.K_BACKSPACE:
                    self.form_data[active_key] = self.form_data[active_key][:-1]
                elif event.key == pygame.K_SPACE:
                    # Explicitly handle space key for text input
                    self.form_data[active_key] += ' '
                else:
                    self.form_data[active_key] += event.unicode

    def submit_patient_form(self):
        """Create a single Patient object with a list of exams and add to the queue."""
        print("Submitting form...")
        form_data = self.form_data

        selected_exams = [exam for exam, checked in self.form_checked_exams.items() if checked]

        if not selected_exams:
            print("Warning: No exams selected.")
            self.reset_form_state()
            return

        try:
            age = int(form_data["Idade"]) if form_data["Idade"].isdigit() else None
        except ValueError:
            age = None
            print("Warning: Invalid age provided.")

        # Create a single patient with a list of exams
        patient = Patient(
            name=form_data["Nome"],
            company=form_data["Empresa"],
            age=age,
            role=form_data["Função"],
            exams_list=selected_exams,
            exam_type=selected_exams[0],  # Set the first exam as the current one
            is_manual=True  # Mark as manually added via form
        )

        self.queue_manager.add_patient(patient)
        print(f"  + Added patient {patient.name} with {len(selected_exams)} exams.")

        self.reset_form_state()

    def reset_form_state(self):
        """Reset the form to its initial state and close it."""
        self.form_active = False
        self.focused_element_index = -1
        self.active_input_index = -1  # Keep for backward compatibility
        self.form_data = {"Nome": "", "Empresa": "", "Idade": "", "Função": ""}
        self.form_checked_exams = {exam: False for exam in ExamType}
    
    def update_display(self):
        """Update the display"""
        self.screen.fill(COLORS['background'])
        
        self.draw_header()
        self.draw_rooms_panel()
        self.draw_queues_panel()
        self.draw_buttons()

        if self.form_active:
            self.draw_patient_form()
        
        pygame.display.flip()

    def draw_patient_form(self):
        """Draw the patient data entry form."""
        form_width = 600
        form_height = 698
        form_x = (self.width - form_width) // 2
        form_y = (self.height - form_height) // 2
        form_rect = pygame.Rect(form_x, form_y, form_width, form_height)

        # Draw form background and border
        pygame.draw.rect(self.screen, COLORS['light'], form_rect, border_radius=10)
        pygame.draw.rect(self.screen, COLORS['primary'], form_rect, 3, border_radius=10)

        # Title
        title_text = self.large_font.render("Adicionar Novo Paciente", True, COLORS['dark'])
        self.screen.blit(title_text, (form_x + 20, form_y + 20))

        # Input fields
        self.form_input_rects = []
        input_y = form_y + 80
        for i, (label, value) in enumerate(self.form_data.items()):
            label_text = self.font.render(f"{label}:", True, COLORS['dark'])
            self.screen.blit(label_text, (form_x + 30, input_y + 5))

            input_rect = pygame.Rect(form_x + 120, input_y, form_width - 150, 30)
            self.form_input_rects.append(input_rect)

            # Draw input box
            is_focused = self._is_input_focused(i)
            border_color = COLORS['primary'] if is_focused else COLORS['dark']
            pygame.draw.rect(self.screen, COLORS['background'], input_rect)
            pygame.draw.rect(self.screen, border_color, input_rect, 2, border_radius=5)

            value_text = self.font.render(value, True, COLORS['dark'])
            self.screen.blit(value_text, (input_rect.x + 5, input_rect.y + 7))
            input_y += 38

        # Exam checkboxes
        self.form_checkbox_rects = {}
        check_y = input_y + 20
        check_x_offset = 0
        col_width = (form_width - 60) // 2

        label_text = self.font.render("Exames a Realizar:", True, COLORS['dark'])
        self.screen.blit(label_text, (form_x + 30, check_y))
        check_y += 30

        for i, exam in enumerate(ExamType):
            col = i // 5
            row = i % 5

            check_x = form_x + 30 + col * col_width
            current_check_y = check_y + row * 28

            box = pygame.Rect(check_x, current_check_y, 20, 20)
            self.form_checkbox_rects[exam] = box

            # Draw checkbox with focus indicator
            is_focused = self._is_checkbox_focused(i)
            border_color = COLORS['primary'] if is_focused else COLORS['dark']
            pygame.draw.rect(self.screen, border_color, box, 2, border_radius=3)
            if self.form_checked_exams[exam]:
                pygame.draw.line(self.screen, COLORS['success'], (box.x + 3, box.y + 10), (box.x + 8, box.y + 15), 3)
                pygame.draw.line(self.screen, COLORS['success'], (box.x + 8, box.y + 15), (box.x + 17, box.y + 5), 3)

            exam_name = EXAM_NAMES.get(exam, exam.value)
            exam_text = self.small_font.render(exam_name, True, COLORS['dark'])
            self.screen.blit(exam_text, (check_x + 25, current_check_y + 4))

        # Submit and Cancel buttons
        button_y = form_y + form_height - 62
        self.form_submit_button = pygame.Rect(form_x + form_width - 250, button_y, 100, 40)
        self.form_cancel_button = pygame.Rect(form_x + form_width - 130, button_y, 100, 40)

        # Draw Submit button with focus indicator
        is_submit_focused = self._is_button_focused(0)
        submit_border_color = COLORS['primary'] if is_submit_focused else COLORS['dark']
        pygame.draw.rect(self.screen, COLORS['success'], self.form_submit_button, border_radius=5)
        pygame.draw.rect(self.screen, submit_border_color, self.form_submit_button, 3, border_radius=5)
        submit_text = self.font.render("Submit", True, COLORS['light'])
        self.screen.blit(submit_text, (self.form_submit_button.x + 25, self.form_submit_button.y + 12))

        # Draw Cancel button with focus indicator
        is_cancel_focused = self._is_button_focused(1)
        cancel_border_color = COLORS['primary'] if is_cancel_focused else COLORS['dark']
        pygame.draw.rect(self.screen, COLORS['danger'], self.form_cancel_button, border_radius=5)
        pygame.draw.rect(self.screen, cancel_border_color, self.form_cancel_button, 3, border_radius=5)
        cancel_text = self.font.render("Cancel", True, COLORS['light'])
        self.screen.blit(cancel_text, (self.form_cancel_button.x + 25, self.form_cancel_button.y + 12))

    def _is_input_focused(self, input_index: int) -> bool:
        """Check if an input field is currently focused"""
        return self.focused_element_index == input_index

    def _is_checkbox_focused(self, checkbox_index: int) -> bool:
        """Check if a checkbox is currently focused"""
        return self.focused_element_index == 4 + checkbox_index

    def _is_button_focused(self, button_index: int) -> bool:
        """Check if a button is currently focused"""
        return self.focused_element_index == 14 + button_index

    def draw_buttons(self):
        """Draw control buttons."""
        # Add Patient Button
        pygame.draw.rect(self.screen, COLORS['primary'], self.add_patient_button, border_radius=5)
        add_text = self.font.render("Add Patient", True, COLORS['light'])
        self.screen.blit(add_text, (self.add_patient_button.x + 10, self.add_patient_button.y + 12))

        # Simulate Button
        pygame.draw.rect(self.screen, COLORS['success'], self.simulate_button, border_radius=5)
        sim_text = self.font.render("Simulate", True, COLORS['light'])
        self.screen.blit(sim_text, (self.simulate_button.x + 20, self.simulate_button.y + 12))

        # Reset Button
        pygame.draw.rect(self.screen, COLORS['danger'], self.reset_button, border_radius=5)
        reset_text = self.font.render("Reset", True, COLORS['light'])
        self.screen.blit(reset_text, (self.reset_button.x + 30, self.reset_button.y + 12))

    def run(self):
        """Main display loop"""
        while self.running:
            self.handle_events()
            self.update_display()
            self.clock.tick(30)  # 30 FPS
        
        pygame.quit()
    
    def stop(self):
        """Stop the display"""
        self.running = False


class BrazilianHealthcareQueueManager:
    """Queue manager with smart distribution for Brazilian healthcare"""
    
    def __init__(self, simulator=None):
        self.simulator = simulator
        self.exam_rooms: Dict[str, ExamRoom] = {}
        self.exam_queues: Dict[str, ExamQueue] = {}
        self.staff: Dict[str, Staff] = {}
        self.patient_history: List[Patient] = []
        self.active_patients: Dict[str, dict] = {}
        
        # Smart queue distributor
        self.distributor = SmartQueueDistributor()
        
        # Threading
        self._lock = threading.Lock()
        self._running = False
        self._monitor_thread = None
        self.action_queue = queue.Queue()
    
    def add_exam_room(self, room: ExamRoom):
        """Add exam room"""
        with self._lock:
            self.exam_rooms[room.room_id] = room
            self.distributor.add_exam_room(room)

            if room.assigned_staff:
                self.staff[room.assigned_staff.staff_id] = room.assigned_staff

    def add_exam_queue(self, queue: ExamQueue):
        """Add exam queue"""
        with self._lock:
            self.exam_queues[queue.queue_id] = queue
            self.distributor.add_exam_queue(queue)
    
    def find_next_exam_with_shortest_wait(self, exam_types: List[ExamType]) -> ExamType:
        """Find the exam with shortest waiting time from the list"""
        if not exam_types:
            raise ValueError("No exam types provided")

        print(f"🔍 Finding next exam with shortest wait from: {exam_types}")

        # Get wait times for each exam type
        exam_wait_times = []
        for exam_type in exam_types:
            wait_time = self.get_wait_time_for_exam(exam_type)
            exam_wait_times.append((exam_type, wait_time))
            print(f"  - {exam_type}: {wait_time:.1f}s wait")

        # Sort by wait time (shortest first)
        exam_wait_times.sort(key=lambda x: x[1])
        best_exam, best_wait_time = exam_wait_times[0]

        print(f"📋 Best exam: {best_exam} with {best_wait_time:.1f}s wait")
        return best_exam

    def get_wait_time_for_exam(self, exam_type: ExamType) -> float:
        """Get estimated wait time for a specific exam type"""
        # Find compatible queues for this exam type
        compatible_queues = []
        for queue_id, queue in self.exam_queues.items():
            if exam_type in queue.exam_types:
                compatible_queues.append((queue_id, queue))

        if not compatible_queues:
            print(f"⚠️ No compatible queues found for exam type: {exam_type}")
            return float('inf')  # Very high wait time if no queue available

        # Return the minimum wait time among compatible queues
        min_wait_time = min(queue.get_estimated_wait_time() for _, queue in compatible_queues)
        return min_wait_time
    
    def add_patient(self, patient: Patient) -> bool:
        """Add patient using smart queue distribution"""
        try:
            with self._lock:
                print(f"🔍 Add patient called for: {patient.name} (ID: {patient.patient_id}) with exam: {patient.exam_type}")
                print(f"📋 Patient exams_list: {patient.exams_list}")

                # Check if patient is already in history
                existing_patient = None
                for p in self.patient_history:
                    if p.patient_id == patient.patient_id:
                        existing_patient = p
                        print(f"⚠️ Patient {patient.patient_id} already exists in history")
                        break

                if existing_patient:
                    print(f"⚠️ Updating existing patient instead of adding duplicate")
                    # Update existing patient instead of adding duplicate
                    existing_patient.exam_type = patient.exam_type
                    existing_patient.exams_list = patient.exams_list.copy()
                    existing_patient.status = patient.status
                    patient = existing_patient
                    print(f"✅ Patient {patient.patient_id} updated with new exam_type: {patient.exam_type}")

                success = self.distributor.assign_patient_to_best_queue(patient)
                print(f"✅ Add patient result: {success}")

                if success:
                    # Only add to history if not already there
                    if not existing_patient:
                        self.patient_history.append(patient)
                        print(f"📝 Patient added to history")
                    else:
                        print(f"📝 Patient updated in history")
                else:
                    print(f"❌ Failed to add patient to any queue")
                    print(f"❌ Available queues: {list(self.exam_queues.keys())}")
                    for queue_id, queue in self.exam_queues.items():
                        print(f"   - {queue_id}: {queue.exam_types} (patients: {len(queue.patients)})")
                return success

        except Exception as e:
            print(f"❌ Exception in add_patient: {e}")
            print(f"❌ Patient details: name={patient.name}, exam_type={patient.exam_type}, exams_list={patient.exams_list}")
            return False
    
    def reset_system(self):
        """Reset all queues and patient data."""
        with self._lock:
            for queue in self.exam_queues.values():
                queue.patients.clear()
                queue.first_patient_service_start = None

            # Note: This is a simple reset. For a full reset, we might need to
            # re-initialize rooms and staff if their states can change permanently.
            # For now, we assume only dynamic patient data needs clearing.
            self.active_patients.clear()
            self.patient_history.clear()
            print("🔄 System has been reset.")

    def process_next_patient(self, room_id: str) -> bool:
        """Process next patient in compatible queue"""
        with self._lock:
            if room_id not in self.exam_rooms:
                return False
            
            room = self.exam_rooms[room_id]
            
            if room.is_occupied or not room.assigned_staff or not room.assigned_staff.is_available:
                return False
            
            # Find queue with patients for this room's exam types
            next_patient = None
            source_queue = None
            
            # First try to find patients with completed prerequisites
            for queue_id, queue in self.exam_queues.items():
                for exam_type in room.exam_types:
                    if exam_type in queue.exam_types:
                        patient = queue.get_next_patient()  # This checks prerequisites
                        if patient and patient.exam_type in room.exam_types:
                            next_patient = patient
                            source_queue = queue
                            break
                if next_patient:
                    break
            
            # If no patient with completed prerequisites, take any waiting patient
            if not next_patient:
                for queue_id, queue in self.exam_queues.items():
                    for exam_type in room.exam_types:
                        if exam_type in queue.exam_types and queue.patients:
                            # Take first patient regardless of prerequisites
                            for patient in queue.patients:
                                if patient.exam_type in room.exam_types:
                                    next_patient = patient
                                    source_queue = queue
                                    break
                            if next_patient:
                                break
                    if next_patient:
                        break
            
            if not next_patient or not source_queue:
                return False
            
            # Start service countdown for first patient before removing them
            source_queue.start_first_patient_service()
            
            # Assign patient to room
            source_queue.remove_patient(next_patient.patient_id)
            room.is_occupied = True
            room.current_patient = next_patient.patient_id
            room.service_end_time = datetime.now() + timedelta(seconds=next_patient.estimated_duration)
            
            # Update staff
            room.assigned_staff.is_available = False
            room.assigned_staff.current_patient = next_patient.patient_id
            room.assigned_staff.service_end_time = room.service_end_time
            
            # Update patient
            next_patient.status = ServiceStatus.IN_SERVICE
            next_patient.assigned_room = room_id
            
            self.active_patients[next_patient.patient_id] = {
                'room_id': room_id,
                'start_time': datetime.now(),
                'estimated_end': room.service_end_time
            }
            
            return True
    
    def complete_service(self, patient_id: str) -> bool:
        """Complete service for patient"""
        try:
            with self._lock:
                print(f"🔍 Complete service called for patient: {patient_id}")
                if patient_id not in self.active_patients:
                    print(f"❌ Patient {patient_id} not in active_patients")
                    return False

                service_info = self.active_patients[patient_id]
                room_id = service_info['room_id']
                room = self.exam_rooms[room_id]

                # Free room and staff
                room.is_occupied = False
                room.current_patient = None
                room.service_end_time = None

                if room.assigned_staff:
                    room.assigned_staff.is_available = True
                    room.assigned_staff.current_patient = None
                    room.assigned_staff.service_end_time = None

                # Update patient
                patient_to_update = None
                print(f"📋 Searching for patient {patient_id} in patient_history (length: {len(self.patient_history)})")
                for p in self.patient_history:
                    print(f"  - Checking patient: {p.patient_id}, name: {p.name}")
                    if p.patient_id == patient_id:
                        patient_to_update = p
                        print(f"  ✅ Found patient: {patient_to_update.name}")
                        break

                if patient_to_update:
                    print(f"📝 Found patient in history: {patient_to_update.name}, current exam: {patient_to_update.exam_type}")
                    print(f"📋 Patient exams_list before removal: {patient_to_update.exams_list}")
                    print(f"📋 Patient exams_completed_list before: {patient_to_update.exams_completed_list}")

                    # Move completed exam from exams_list to exams_completed_list
                    if patient_to_update.exam_type and patient_to_update.exam_type in patient_to_update.exams_list:
                        # Add to completed list
                        patient_to_update.exams_completed_list.append(patient_to_update.exam_type)
                        print(f"✅ Added completed exam to list: {patient_to_update.exam_type}")

                        # Remove from exams_list
                        patient_to_update.exams_list.remove(patient_to_update.exam_type)
                        print(f"✅ Removed completed exam from list: {patient_to_update.exam_type}")
                        print(f"📋 Patient exams_list after removal: {patient_to_update.exams_list}")
                        print(f"📋 Patient exams_completed_list after: {patient_to_update.exams_completed_list}")

                    # Check for next exam with shortest waiting time
                    if patient_to_update.exams_list:
                        try:
                            # Find the exam with shortest waiting time
                            next_exam_type = self.find_next_exam_with_shortest_wait(patient_to_update.exams_list)
                            print(f"🔄 Next exam with shortest wait: {next_exam_type}")

                            # Update patient for next exam
                            patient_to_update.exam_type = next_exam_type
                            patient_to_update.status = ServiceStatus.WAITING
                            print(f"🔄 Setting patient exam_type to: {patient_to_update.exam_type}")

                            # Re-queue patient for next exam
                            success = self.add_patient(patient_to_update)
                            print(f"🔄 Add patient result: {success}")
                            if success:
                                print(f"🔄 Paciente {patient_id} re-enfileirado para próximo exame: {patient_to_update.exam_name}")
                            else:
                                print(f"❌ Failed to re-queue patient {patient_id}")
                                print(f"❌ Patient details: name={patient_to_update.name}, exam_type={patient_to_update.exam_type}")
                        except Exception as requeue_error:
                            print(f"❌ Exception during re-queueing: {requeue_error}")
                            print(f"❌ Patient: {patient_to_update.name}, exam_type: {patient_to_update.exam_type}")
                    else:
                        # All exams completed
                        patient_to_update.status = ServiceStatus.COMPLETED
                        print(f"✅ Todos os exames concluídos para o paciente {patient_id}")
                        print(f"📋 Final exams_completed_list: {patient_to_update.exams_completed_list}")
                else:
                    print(f"❌ Patient {patient_id} not found in patient_history")
                    print(f"📋 Active patients: {list(self.active_patients.keys())}")
                    print(f"📋 Patient history IDs: {[p.patient_id for p in self.patient_history]}")

                del self.active_patients[patient_id]
                return True

        except Exception as e:
            print(f"❌ Exception in complete_service: {e}")
            print(f"❌ Patient ID: {patient_id}")
            return False
    
    def start_monitoring(self):
        """Start background monitoring"""
        if not self._running:
            self._running = True
            self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self._monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join()
    
    def _monitor_loop(self):
        """Background monitoring loop"""
        while self._running:
            try:
                # Check for and process actions from the queue
                try:
                    action = self.action_queue.get_nowait()
                    if action == 'simulate_burst':
                        self.simulator.simulate_patient_burst()
                    elif action == 'reset_system':
                        self.reset_system()
                except queue.Empty:
                    pass  # No actions to process

                current_time = datetime.now()
                
                # Check for completed services
                for patient_id, service_info in list(self.active_patients.items()):
                    if service_info['estimated_end'] <= current_time:
                        print(f"🔍 Complete service called for patient: {patient_id}")
                        self.complete_service(patient_id)
                    else:
                        # Debug: show remaining time for patients still in service
                        remaining = (service_info['estimated_end'] - current_time).total_seconds()
                        print(f"⏳ Patient {patient_id} still in service, {remaining:.1f}s remaining")
                
                # Try to process next patients
                processed_count = 0
                for room_id in self.exam_rooms.keys():
                    if self.process_next_patient(room_id):
                        processed_count += 1
                
                if processed_count > 0:
                    print(f"🏥 Processados {processed_count} pacientes para atendimento")
                
                time.sleep(1)  # Check more frequently for better responsiveness
                
            except Exception as e:
                print(f"Error in monitoring: {e}")
                time.sleep(5)