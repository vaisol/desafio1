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
    'technician': (255, 140, 0)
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


AVATAR_IMAGE = None


def _draw_fallback_avatar(surface, x, y, size, color, priority=1):
    """Draw a fallback avatar with a priority-colored background."""
    # Determine background color based on priority, consistent with the main function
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

    # Draw the background color
    if background_color:
        pygame.draw.rect(surface, background_color, avatar_rect, border_radius=8)

    # Draw a placeholder "P" to indicate a missing image but maintain visualization
    font = pygame.font.Font(None, int(size * 0.8))
    text = font.render("P", True, COLORS['dark'])
    text_rect = text.get_rect(center=avatar_rect.center)
    surface.blit(text, text_rect)


def draw_human_avatar(surface, x, y, size, color, priority=1, animate=False):
    """Draw a human avatar from an image with a priority-colored background."""
    global AVATAR_IMAGE

    if AVATAR_IMAGE is None:
        try:
            AVATAR_IMAGE = pygame.image.load("avatar1.png").convert_alpha()
        except pygame.error:
            AVATAR_IMAGE = False

    if AVATAR_IMAGE is False:
        _draw_fallback_avatar(surface, x, y, size, color, priority)
        return

    # Determine background color based on priority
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

    # Draw the background color
    if background_color:
        pygame.draw.rect(surface, background_color, avatar_rect, border_radius=8)

    # Scale and draw the avatar image
    scaled_avatar = pygame.transform.scale(AVATAR_IMAGE, (size, size))

    if animate:
        # Simple backflip animation: flip vertically every half-second
        if int(time.time() * 2) % 2 == 1:
            scaled_avatar = pygame.transform.flip(scaled_avatar, False, True)

    surface.blit(scaled_avatar, avatar_rect)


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
        compatible_queues = []
        
        for queue_id, queue in self.exam_queues.items():
            if patient.exam_type in queue.exam_types:
                wait_time = queue.get_estimated_wait_time()
                compatible_queues.append((queue_id, wait_time))
        
        if not compatible_queues:
            return None
        
        # Sort by wait time (shortest first)
        compatible_queues.sort(key=lambda x: x[1])
        return compatible_queues[0][0]
    
    def assign_patient_to_best_queue(self, patient: Patient) -> bool:
        """Assign patient to the queue with shortest wait time"""
        best_queue_id = self.find_best_queue_for_patient(patient)
        
        if best_queue_id and best_queue_id in self.exam_queues:
            return self.exam_queues[best_queue_id].add_patient(patient)
        
        return False


class BrazilianHealthcarePygameDisplay:
    """Pygame display for Brazilian healthcare queue system"""
    
    def __init__(self, queue_manager, simulator, width=1400, height=900):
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
        self.title_font = pygame.font.Font(None, 24)
        self.large_font = pygame.font.Font(None, 32)
        
        # Clock
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Layout
        self.header_height = 80
        self.sidebar_width = 300
        self.queue_panel_width = (width - self.sidebar_width) // 2

        # Buttons
        self.add_patient_button = pygame.Rect(self.width - 290, self.height - 60, 120, 40)
        self.simulate_button = pygame.Rect(self.width - 160, self.height - 60, 100, 40)
        self.reset_button = pygame.Rect(self.width - 50, self.height - 60, 40, 40)
    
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
        room_height = 70
        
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
                
                status = "OCUPADO" if not staff.is_available else "LIVRE"
                status_text = self.small_font.render(status, True, COLORS['light'])
                self.screen.blit(status_text, (room_rect.x + 5, room_rect.y + 55))
            
            # Current patient
            if room.current_patient:
                patient_text = self.small_font.render(f"Paciente: {room.current_patient}", 
                                                     True, COLORS['light'])
                self.screen.blit(patient_text, (room_rect.x + 120, room_rect.y + 25))
                
                if room.service_end_time:
                    remaining = (room.service_end_time - datetime.now()).total_seconds() / 60
                    time_text = self.small_font.render(f"{remaining:.0f}min", True, COLORS['light'])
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
        queue_height = 200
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
                wait_text = self.small_font.render(f"Tempo estimado: {wait_time:.0f}min", 
                                                  True, COLORS['info'])
                self.screen.blit(wait_text, (queue_rect.x + 5, queue_rect.y + 25))
            
            # Draw patients as human avatars
            avatar_size = 60
            avatars_per_row = (queue_width - 20) // (avatar_size + 10)
            
            for j, patient in enumerate(queue.patients[:15]):  # Show max 15 patients
                avatar_row = j // avatars_per_row
                avatar_col = j % avatars_per_row
                
                avatar_x = queue_rect.x + 10 + avatar_col * (avatar_size + 10) + avatar_size // 2
                avatar_y = queue_rect.y + 50 + avatar_row * (avatar_size + 15) + avatar_size // 2
                
                # Avatar color based on exam type
                avatar_color = EXAM_COLORS.get(patient.exam_type, COLORS['info'])
                
                # Check for animation trigger
                should_animate = (j == 0 and estimated_wait <= 2)

                # Draw human avatar
                draw_human_avatar(self.screen, avatar_x, avatar_y, avatar_size, 
                                avatar_color, patient.priority_level, animate=should_animate)
                
                # Patient position and ID below avatar
                position_text = f"#{j+1}"
                pos_text = self.small_font.render(position_text, True, COLORS['dark'])
                pos_rect = pos_text.get_rect(center=(avatar_x, avatar_y + avatar_size))
                self.screen.blit(pos_text, pos_rect)
                
                # Individual wait time based on queue position
                patient_position = j + 1  # Position in queue (1-based)
                estimated_wait = queue.get_individual_wait_time(patient.patient_id)
                
                # For first patient, show countdown with special formatting
                if patient_position == 1 and queue.first_patient_service_start:
                    # Show countdown in green with special indicator
                    wait_text = self.small_font.render(f"⏱{estimated_wait:.0f}m", True, COLORS['success'])
                elif patient_position == 1:
                    # First patient but service not started yet
                    wait_text = self.small_font.render(f"▶{estimated_wait:.0f}m", True, COLORS['warning'])
                else:
                    # Other patients show cumulative wait time
                    wait_text = self.small_font.render(f"{estimated_wait:.0f}m", True, COLORS['info'])
                
                wait_rect = wait_text.get_rect(center=(avatar_x, avatar_y + avatar_size + 15))
                self.screen.blit(wait_text, wait_rect)
                
                # Prerequisites indicator
                if not patient.has_completed_prerequisites():
                    pygame.draw.circle(self.screen, COLORS['warning'], 
                                     (avatar_x + avatar_size//3, avatar_y - avatar_size//3), 6)
                    warning_text = self.small_font.render("!", True, COLORS['dark'])
                    self.screen.blit(warning_text, (avatar_x + avatar_size//3 - 3, 
                                                   avatar_y - avatar_size//3 - 6))
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self.simulator.running:
                    if self.add_patient_button.collidepoint(event.pos):
                        self.simulator.add_single_patient()
                    elif self.simulate_button.collidepoint(event.pos):
                        # Default simulation of 10 minutes from button
                        self.simulator.start_simulation(duration_minutes=10)
                    elif self.reset_button.collidepoint(event.pos):
                        self.queue_manager.reset_system()
    
    def update_display(self):
        """Update the display"""
        self.screen.fill(COLORS['background'])
        
        self.draw_header()
        self.draw_rooms_panel()
        self.draw_queues_panel()
        self.draw_buttons()
        
        pygame.display.flip()
    
    def draw_buttons(self):
        """Draw control buttons if simulation is not active."""
        if not self.simulator.running:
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
            reset_text = self.font.render("R", True, COLORS['light'])
            self.screen.blit(reset_text, (self.reset_button.x + 15, self.reset_button.y + 12))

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
    
    def __init__(self):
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
    
    def add_patient(self, patient: Patient) -> bool:
        """Add patient using smart queue distribution"""
        with self._lock:
            success = self.distributor.assign_patient_to_best_queue(patient)
            if success:
                self.patient_history.append(patient)
            return success
    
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
            room.service_end_time = datetime.now() + timedelta(minutes=next_patient.estimated_duration)
            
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
        with self._lock:
            if patient_id not in self.active_patients:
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
            for patient in self.patient_history:
                if patient.patient_id == patient_id:
                    patient.status = ServiceStatus.COMPLETED
                    break
            
            del self.active_patients[patient_id]
            return True
    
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
                current_time = datetime.now()
                
                # Check for completed services
                for patient_id, service_info in list(self.active_patients.items()):
                    if service_info['estimated_end'] <= current_time:
                        self.complete_service(patient_id)
                
                # Try to process next patients
                processed_count = 0
                for room_id in self.exam_rooms.keys():
                    if self.process_next_patient(room_id):
                        processed_count += 1
                
                if processed_count > 0:
                    print(f"🏥 Processados {processed_count} pacientes para atendimento")
                
                time.sleep(3)  # Check every 3 seconds
                
            except Exception as e:
                print(f"Error in monitoring: {e}")
                time.sleep(5)