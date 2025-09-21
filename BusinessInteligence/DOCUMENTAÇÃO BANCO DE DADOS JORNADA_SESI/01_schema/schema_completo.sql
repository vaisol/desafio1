-- MySQL Script - Banco de Dados Minha Jornada SESI
-- Versão: 1.0
-- Data: 21/09/2025
-- Descrição: Schema completo do banco de dados que suporta o sistema Minha Jornada SESI

-- Configurações iniciais
SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- -----------------------------------------------------
-- Schema sesi_jornada
-- -----------------------------------------------------
DROP SCHEMA IF EXISTS `sesi_jornada` ;

-- -----------------------------------------------------
-- Schema sesi_jornada
-- -----------------------------------------------------
CREATE SCHEMA IF NOT EXISTS `sesi_jornada` DEFAULT CHARACTER SET utf8mb4 ;
USE `sesi_jornada` ;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`empresa`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`empresa` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`empresa` (
  `Pk_id_Emp` INT(11) NOT NULL,
  `Nome_Emp` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome ou razão social da empresa',
  `CNPJ_Emp` VARCHAR(18) NULL DEFAULT NULL COMMENT 'CNPJ da empresa no formato XX.XXX.XXX/XXXX-XX',
  `Contato_Emp` VARCHAR(20) NULL DEFAULT NULL COMMENT 'Telefone de contato principal da empresa',
  PRIMARY KEY (`Pk_id_Emp`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena os dados cadastrais das empresas clientes';

-- -----------------------------------------------------
-- Table `sesi_jornada`.`paciente`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`paciente` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`paciente` (
  `Pk_id_Clte` INT(11) NOT NULL COMMENT 'Identificador único do paciente',
  `CPF_Clte` VARCHAR(14) NULL DEFAULT NULL COMMENT 'CPF do paciente no formato XXX.XXX.XXX-XX',
  `Data_Nasc_Clte` DATE NULL DEFAULT NULL COMMENT 'Data de nascimento do paciente',
  `Funcao_Clte_E_Social` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Função do trabalhador conforme E-Social',
  `Escolaridade_Clte` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Nível de escolaridade do paciente',
  `Acessibilidade_Clte` INT(11) NULL DEFAULT NULL COMMENT 'Código de necessidades de acessibilidade (0=nenhuma)',
  `Genero_Clte` VARCHAR(20) NULL DEFAULT NULL COMMENT 'Gênero do paciente',
  `Email` VARCHAR(100) NULL DEFAULT NULL COMMENT 'E-mail para contato',
  `Celular` VARCHAR(20) NULL DEFAULT NULL COMMENT 'Número de celular com DDD',
  `Nome_Social` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome social do paciente',
  `Nome_Civil` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome civil do paciente',
  `idEmpresa` INT(11) NULL DEFAULT NULL COMMENT 'Referência à empresa onde o paciente trabalha',
  PRIMARY KEY (`Pk_id_Clte`),
  CONSTRAINT `paciente_ibfk_1`
    FOREIGN KEY (`idEmpresa`)
    REFERENCES `sesi_jornada`.`empresa` (`Pk_id_Emp`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena os dados dos trabalhadores atendidos';

CREATE INDEX `idEmpresa` ON `sesi_jornada`.`paciente` (`idEmpresa` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`atendimento`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`atendimento` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`atendimento` (
  `Pk_id_Atend` INT(11) NOT NULL COMMENT 'Identificador único do atendimento',
  `Class_atend` INT(11) NULL DEFAULT NULL COMMENT 'Classificação do atendimento (1=Urgente, 2=Normal, 3=Rotina)',
  `Temp_med_Class_atend` INT(11) NULL DEFAULT NULL COMMENT 'Tempo médio para a classificação em minutos',
  `Data_Atend` DATE NULL DEFAULT NULL COMMENT 'Data do atendimento',
  `Avaliacao_Atend` INT(11) NULL DEFAULT NULL COMMENT 'Avaliação do atendimento (1-5)',
  `Data_atendimento` DATE NULL DEFAULT NULL COMMENT 'Data efetiva do atendimento',
  `idPaciente` INT(11) NULL DEFAULT NULL COMMENT 'Referência ao paciente atendido',
  `Hora_Inicio` TIME NULL DEFAULT NULL COMMENT 'Hora de início do atendimento',
  `Hora_Fim` TIME NULL DEFAULT NULL COMMENT 'Hora de término do atendimento',
  `Tempo_Real_Gasto` INT(11) NULL DEFAULT NULL COMMENT 'Tempo real gasto no atendimento em minutos',
  `Motivo_Atraso` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Descrição do motivo de atraso, se houver',
  `Equipamento_Usado` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Equipamento utilizado no atendimento',
  `Nivel_Dificuldade` INT(11) NULL DEFAULT NULL COMMENT 'Nível de dificuldade do atendimento (1-5)',
  `Preparacao_Extra` TINYINT(1) NULL DEFAULT 0 COMMENT 'Indica se houve necessidade de preparação extra',
  `Interrupcoes` INT(11) NULL DEFAULT 0 COMMENT 'Número de interrupções durante o atendimento',
  `Problema_Tecnico` TINYINT(1) NULL DEFAULT 0 COMMENT 'Indica se houve problema técnico durante o atendimento',
  PRIMARY KEY (`Pk_id_Atend`),
  CONSTRAINT `atendimento_ibfk_1`
    FOREIGN KEY (`idPaciente`)
    REFERENCES `sesi_jornada`.`paciente` (`Pk_id_Clte`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Registra os atendimentos realizados';

CREATE INDEX `idPaciente` ON `sesi_jornada`.`atendimento` (`idPaciente` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`causa_atraso`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`causa_atraso` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`causa_atraso` (
  `Pk_id_Causa` INT(11) NOT NULL AUTO_INCREMENT COMMENT 'Identificador único da causa de atraso',
  `Pk_id_Atend` INT(11) NULL DEFAULT NULL COMMENT 'Referência ao atendimento relacionado',
  `Tipo_Causa` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Tipo da causa (Equipamento, Funcionário, Paciente, Processo)',
  `Descricao_Causa` VARCHAR(200) NULL DEFAULT NULL COMMENT 'Descrição detalhada da causa do atraso',
  `Tempo_Perdido_Min` INT(11) NULL DEFAULT NULL COMMENT 'Tempo perdido em minutos',
  `Gravidade` INT(11) NULL DEFAULT NULL COMMENT 'Gravidade do atraso (1-5)',
  `Data_Ocorrencia` DATETIME NULL DEFAULT NULL COMMENT 'Data e hora da ocorrência do atraso',
  PRIMARY KEY (`Pk_id_Causa`),
  CONSTRAINT `causa_atraso_ibfk_1`
    FOREIGN KEY (`Pk_id_Atend`)
    REFERENCES `sesi_jornada`.`atendimento` (`Pk_id_Atend`)
) ENGINE = InnoDB AUTO_INCREMENT = 44 DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Registra as causas de atrasos nos atendimentos';

CREATE INDEX `Pk_id_Atend` ON `sesi_jornada`.`causa_atraso` (`Pk_id_Atend` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`sala`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`sala` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`sala` (
  `Pk_id_Sala` INT(11) NOT NULL COMMENT 'Identificador único da sala',
  `Num_Sala` INT(11) NULL DEFAULT NULL COMMENT 'Número da sala',
  `Nome_Sala` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome descritivo da sala',
  `Tipo_Sala` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Tipo da sala (Cardiologia, Laboratório, etc.)',
  `Capacidade_Pessoas` INT(11) NULL DEFAULT NULL COMMENT 'Capacidade máxima de pessoas',
  `Area_m2` DECIMAL(6,2) NULL DEFAULT NULL COMMENT 'Área em metros quadrados',
  `Status_Sala` VARCHAR(20) NULL DEFAULT 'Ativo' COMMENT 'Status da sala (Ativo, Manutenção, Inativo)',
  `Observacoes` TEXT NULL DEFAULT NULL COMMENT 'Observações adicionais sobre a sala',
  PRIMARY KEY (`Pk_id_Sala`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena informações sobre as salas de atendimento';

-- -----------------------------------------------------
-- Table `sesi_jornada`.`equipamento`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`equipamento` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`equipamento` (
  `Pk_id_Equip` INT(11) NOT NULL AUTO_INCREMENT COMMENT 'Identificador único do equipamento',
  `Nome_Equipamento` VARCHAR(100) NOT NULL COMMENT 'Nome do equipamento',
  `Modelo` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Modelo do equipamento',
  `Ano_Fabricacao` INT(11) NULL DEFAULT NULL COMMENT 'Ano de fabricação',
  `Status_Funcionamento` VARCHAR(20) NULL DEFAULT NULL COMMENT 'Status de funcionamento (Ótimo, Bom, Regular, Ruim)',
  `Ultima_Manutencao` DATE NULL DEFAULT NULL COMMENT 'Data da última manutenção',
  `Tempo_Medio_Operacao` INT(11) NULL DEFAULT NULL COMMENT 'Tempo médio de operação em minutos',
  `Disponibilidade_Percentual` DECIMAL(5,2) NULL DEFAULT NULL COMMENT 'Percentual de disponibilidade do equipamento',
  `FK_id_Sala` INT(11) NULL DEFAULT NULL COMMENT 'Referência à sala onde o equipamento está localizado',
  PRIMARY KEY (`Pk_id_Equip`),
  CONSTRAINT `fk_equipamento_sala`
    FOREIGN KEY (`FK_id_Sala`)
    REFERENCES `sesi_jornada`.`sala` (`Pk_id_Sala`)
    ON DELETE NO ACTION
    ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 9 DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena informações sobre os equipamentos utilizados nos exames';

CREATE INDEX `idx_equipamento_sala` ON `sesi_jornada`.`equipamento` (`FK_id_Sala` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`exame`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`exame` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`exame` (
  `Pk_id_Exm` INT(11) NOT NULL COMMENT 'Identificador único do exame',
  `Nome_Exm` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome do exame',
  `Temp_med_Exm_SESI` INT(11) NULL DEFAULT NULL COMMENT 'Tempo médio do exame no SESI em minutos',
  `Temp_med_Exm_Ext` INT(11) NULL DEFAULT NULL COMMENT 'Tempo médio do exame em serviços externos em minutos',
  `Prioridade_Exm` INT(11) NULL DEFAULT NULL COMMENT 'Prioridade do exame (1=Alta, 2=Média, 3=Baixa)',
  `Categoria_Exame` VARCHAR(50) NULL DEFAULT NULL COMMENT 'Categoria do exame (Laboratorial, Cardiológico, etc.)',
  `Equipamento_Necessario` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Equipamento necessário para realizar o exame',
  `Nivel_Complexidade` INT(11) NULL DEFAULT NULL COMMENT 'Nível de complexidade do exame (1-5)',
  `Preparacao_Paciente_Min` INT(11) NULL DEFAULT NULL COMMENT 'Tempo necessário para preparação do paciente em minutos',
  `Requer_Jejum` TINYINT(1) NULL DEFAULT 0 COMMENT 'Indica se o exame requer jejum',
  `Requer_Especialista` TINYINT(1) NULL DEFAULT 0 COMMENT 'Indica se o exame requer especialista',
  `Custo_Exame` DECIMAL(8,2) NULL DEFAULT 0.00 COMMENT 'Custo do exame em reais',
  `Categoria_Custo` VARCHAR(20) NULL DEFAULT 'Padrão' COMMENT 'Categoria de custo: Baixo, Médio, Alto, Premium',
  PRIMARY KEY (`Pk_id_Exm`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Catálogo de exames disponíveis';

-- -----------------------------------------------------
-- Table `sesi_jornada`.`funcionario`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`funcionario` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`funcionario` (
  `Pk_id_Func` INT(11) NOT NULL COMMENT 'Identificador único do funcionário',
  `Avaliacao_mensal_Func` INT(11) NULL DEFAULT NULL COMMENT 'Avaliação mensal do funcionário (1-5)',
  `Funcao` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Função do funcionário',
  `Falta_Func` INT(11) NULL DEFAULT NULL COMMENT 'Número de faltas do funcionário',
  `Nome_func` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Nome completo do funcionário',
  `Anos_Experiencia` INT(11) NULL DEFAULT NULL COMMENT 'Anos de experiência profissional',
  `Especializacao` VARCHAR(100) NULL DEFAULT NULL COMMENT 'Especialização do funcionário',
  `Nivel_Certificacao` INT(11) NULL DEFAULT NULL COMMENT 'Nível de certificação (1-5)',
  `Data_Ultimo_Treinamento` DATE NULL DEFAULT NULL COMMENT 'Data do último treinamento',
  PRIMARY KEY (`Pk_id_Func`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena informações sobre os profissionais que realizam os exames';

-- -----------------------------------------------------
-- Table `sesi_jornada`.`decorre`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`decorre` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`decorre` (
  `Pk_id_Sala` INT(11) NOT NULL COMMENT 'Referência à sala',
  `Pk_id_Exm` INT(11) NOT NULL COMMENT 'Referência ao exame',
  PRIMARY KEY (`Pk_id_Sala`, `Pk_id_Exm`),
  CONSTRAINT `decorre_ibfk_1`
    FOREIGN KEY (`Pk_id_Sala`)
    REFERENCES `sesi_jornada`.`sala` (`Pk_id_Sala`),
  CONSTRAINT `decorre_ibfk_2`
    FOREIGN KEY (`Pk_id_Exm`)
    REFERENCES `sesi_jornada`.`exame` (`Pk_id_Exm`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona salas com exames que podem ser realizados nelas';

CREATE INDEX `Pk_id_Exm` ON `sesi_jornada`.`decorre` (`Pk_id_Exm` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`decorre_atend`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`decorre_atend` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`decorre_atend` (
  `Pk_id_Sala` INT(11) NOT NULL COMMENT 'Referência à sala',
  `Pk_id_Atend` INT(11) NOT NULL COMMENT 'Referência ao atendimento',
  PRIMARY KEY (`Pk_id_Sala`, `Pk_id_Atend`),
  CONSTRAINT `decorre_atend_ibfk_1`
    FOREIGN KEY (`Pk_id_Sala`)
    REFERENCES `sesi_jornada`.`sala` (`Pk_id_Sala`),
  CONSTRAINT `decorre_atend_ibfk_2`
    FOREIGN KEY (`Pk_id_Atend`)
    REFERENCES `sesi_jornada`.`atendimento` (`Pk_id_Atend`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona salas com atendimentos realizados nelas';

CREATE INDEX `Pk_id_Atend` ON `sesi_jornada`.`decorre_atend` (`Pk_id_Atend` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`realiza`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`realiza` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`realiza` (
  `Pk_id_Exm` INT(11) NOT NULL COMMENT 'Referência ao exame',
  `Pk_id_Func` INT(11) NOT NULL COMMENT 'Referência ao funcionário',
  PRIMARY KEY (`Pk_id_Exm`, `Pk_id_Func`),
  CONSTRAINT `realiza_ibfk_1`
    FOREIGN KEY (`Pk_id_Exm`)
    REFERENCES `sesi_jornada`.`exame` (`Pk_id_Exm`),
  CONSTRAINT `realiza_ibfk_2`
    FOREIGN KEY (`Pk_id_Func`)
    REFERENCES `sesi_jornada`.`funcionario` (`Pk_id_Func`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona funcionários com os exames que podem realizar';

CREATE INDEX `Pk_id_Func` ON `sesi_jornada`.`realiza` (`Pk_id_Func` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`relaliza`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`relaliza` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`relaliza` (
  `Pk_id_Clte` INT(11) NOT NULL COMMENT 'Referência ao paciente',
  `Pk_id_Exm` INT(11) NOT NULL COMMENT 'Referência ao exame',
  PRIMARY KEY (`Pk_id_Clte`, `Pk_id_Exm`),
  CONSTRAINT `relaliza_ibfk_1`
    FOREIGN KEY (`Pk_id_Clte`)
    REFERENCES `sesi_jornada`.`paciente` (`Pk_id_Clte`),
  CONSTRAINT `relaliza_ibfk_2`
    FOREIGN KEY (`Pk_id_Exm`)
    REFERENCES `sesi_jornada`.`exame` (`Pk_id_Exm`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona pacientes com exames realizados';

CREATE INDEX `Pk_id_Exm` ON `sesi_jornada`.`relaliza` (`Pk_id_Exm` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`tem`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`tem` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`tem` (
  `Pk_id_Atend` INT(11) NOT NULL COMMENT 'Referência ao atendimento',
  `Pk_id_Func` INT(11) NOT NULL COMMENT 'Referência ao funcionário',
  PRIMARY KEY (`Pk_id_Atend`, `Pk_id_Func`),
  CONSTRAINT `tem_ibfk_1`
    FOREIGN KEY (`Pk_id_Atend`)
    REFERENCES `sesi_jornada`.`atendimento` (`Pk_id_Atend`),
  CONSTRAINT `tem_ibfk_2`
    FOREIGN KEY (`Pk_id_Func`)
    REFERENCES `sesi_jornada`.`funcionario` (`Pk_id_Func`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona atendimentos com funcionários que os realizaram';

CREATE INDEX `Pk_id_Func` ON `sesi_jornada`.`tem` (`Pk_id_Func` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`tem1`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`tem1` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`tem1` (
  `Pk_id_Atend` INT(11) NOT NULL COMMENT 'Referência ao atendimento',
  `Pk_id_Exm` INT(11) NOT NULL COMMENT 'Referência ao exame',
  PRIMARY KEY (`Pk_id_Atend`, `Pk_id_Exm`),
  CONSTRAINT `tem1_ibfk_1`
    FOREIGN KEY (`Pk_id_Atend`)
    REFERENCES `sesi_jornada`.`atendimento` (`Pk_id_Atend`),
  CONSTRAINT `tem1_ibfk_2`
    FOREIGN KEY (`Pk_id_Exm`)
    REFERENCES `sesi_jornada`.`exame` (`Pk_id_Exm`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Relaciona atendimentos com exames realizados';

CREATE INDEX `Pk_id_Exm` ON `sesi_jornada`.`tem1` (`Pk_id_Exm` ASC) VISIBLE;

-- -----------------------------------------------------
-- Table `sesi_jornada`.`temp_med_exame_func`
-- -----------------------------------------------------
DROP TABLE IF EXISTS `sesi_jornada`.`temp_med_exame_func` ;

CREATE TABLE IF NOT EXISTS `sesi_jornada`.`temp_med_exame_func` (
  `Fk_Id_Func` INT(11) NULL DEFAULT NULL COMMENT 'Referência ao funcionário',
  `Exame_Func` INT(11) NULL DEFAULT NULL COMMENT 'Referência ao exame',
  `idFuncionario` INT(11) NULL DEFAULT NULL COMMENT 'Referência ao funcionário (duplicada)',
  `Tempo_Medio` INT(11) NULL DEFAULT NULL COMMENT 'Tempo médio em minutos',
  `Total_Atendimentos` INT(11) NULL DEFAULT NULL COMMENT 'Total de atendimentos realizados',
  `Avaliacao_Media` DECIMAL(3,1) NULL DEFAULT NULL COMMENT 'Avaliação média recebida',
  CONSTRAINT `temp_med_exame_func_ibfk_1`
    FOREIGN KEY (`idFuncionario`)
    REFERENCES `sesi_jornada`.`funcionario` (`Pk_id_Func`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COMMENT = 'Armazena tempos médios de exames por funcionário';

CREATE INDEX `idFuncionario` ON `sesi_jornada`.`temp_med_exame_func` (`idFuncionario` ASC) VISIBLE;

-- -----------------------------------------------------
-- Restaurar configurações
-- -----------------------------------------------------
SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;
