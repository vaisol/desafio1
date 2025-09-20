"""
Brazilian Healthcare Patient Simulation
======================================

Generates patients for Brazilian healthcare exams with realistic distribution.
"""

import random
import time
import threading
from datetime import datetime
from typing import Dict, List

from core_healthcare_br import *


class BrazilianPatientSimulator:
    """Patient simulator for Brazilian healthcare exams"""
    
    def __init__(self, queue_manager):
        self.queue_manager = queue_manager
        self.running = False
        self.simulator_thread = None
        self.patients_added = 0
        self.arrival_interval = 4.0  # 4 seconds between arrivals
        
        # Realistic exam distribution for occupational health
        self.exam_weights = {
            ExamType.CONSULTA_OCUPACIONAL: 0.25,      # Most common
            ExamType.EXAMES_LABORATORIAIS: 0.20,      # Very common
            ExamType.ELETROCARDIOGRAMA: 0.15,         # Common
            ExamType.TVI_ACUIDADE_VISUAL: 0.12,       # Common
            ExamType.AUDIOMETRIA: 0.10,               # Regular
            ExamType.ESPIROMETRIA: 0.08,              # Regular
            ExamType.RX: 0.05,                        # Less common
            ExamType.CONSULTA_OFTALMOLOGICA: 0.03,    # Less common
            ExamType.TESTE_ERGOMETRICO: 0.015,        # Rare
            ExamType.ELETROENCEFALOGRAMA: 0.005       # Very rare
        }
    
    def _generate_realistic_patient(self) -> Patient:
        """Generate patient with realistic Brazilian healthcare exam"""
        # Select exam type based on realistic distribution
        exam_type = random.choices(
            list(self.exam_weights.keys()),
            weights=list(self.exam_weights.values())
        )[0]
        
        # Create patient
        patient = create_sample_patient(exam_type)
        
        # Set realistic priority
        if exam_type in [ExamType.ELETROCARDIOGRAMA, ExamType.TESTE_ERGOMETRICO]:
            patient.priority_level = random.choice([2, 3])  # Higher priority for cardiac
        elif exam_type == ExamType.CONSULTA_OCUPACIONAL:
            patient.priority_level = random.choice([1, 2])  # Normal priority
        else:
            patient.priority_level = 1  # Standard priority
        
        # Simulate prerequisite completion
        for prereq in patient.prerequisites:
            if prereq.type != PrerequisiteType.NONE:
                # 80% chance prerequisites are completed for Brazilian patients
                prereq.completed = random.random() < 0.8
        
        return patient
    
    def start_simulation(self, duration_minutes: int = 30):
        """Start patient arrival simulation"""
        if self.running:
            return
        
        self.running = True
        self.patients_added = 0
        
        def simulation_worker():
            print(f"🏥 Iniciando simulação de pacientes por {duration_minutes} minutos...")
            start_time = datetime.now()
            
            while (datetime.now() - start_time).total_seconds() / 60 < duration_minutes and self.running:
                try:
                    # Generate patient
                    patient = self._generate_realistic_patient()
                    
                    # Add to queue using smart distribution
                    success = self.queue_manager.add_patient(patient)
                    
                    if success:
                        self.patients_added += 1
                        prereq_status = "✅" if patient.has_completed_prerequisites() else "⚠️"
                        
                        print(f"🆕 Paciente {patient.patient_id} chegou")
                        print(f"   Exame: {patient.exam_name}")
                        print(f"   Duração: {patient.estimated_duration}min | Prioridade: {patient.priority_level}")
                        print(f"   Pré-requisitos: {prereq_status}")
                        
                        # Show which queue was selected
                        best_queue = self.queue_manager.distributor.find_best_queue_for_patient(patient)
                        if best_queue:
                            queue = self.queue_manager.exam_queues[best_queue]
                            wait_time = queue.get_estimated_wait_time()
                            print(f"   Fila selecionada: {best_queue} (Tempo estimado: {wait_time:.0f}min)")
                    
                    time.sleep(self.arrival_interval)
                    
                except Exception as e:
                    print(f"Erro na simulação: {e}")
                    time.sleep(5)
            
            print(f"✅ Simulação concluída. {self.patients_added} pacientes adicionados.")
        
        self.simulator_thread = threading.Thread(target=simulation_worker, daemon=True)
        self.simulator_thread.start()
    
    def stop_simulation(self):
        """Stop the simulation"""
        self.running = False
        if self.simulator_thread:
            self.simulator_thread.join(timeout=5)
    
    def get_stats(self) -> Dict:
        """Get simulation statistics"""
        return {
            'patients_added': self.patients_added,
            'simulation_running': self.running,
            'arrival_interval': self.arrival_interval
        }