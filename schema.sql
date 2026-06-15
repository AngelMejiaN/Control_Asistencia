/* ============================================================================
   AttendanceDB — Esquema de ejemplo (FICTICIO)
   ----------------------------------------------------------------------------
   Este esquema reproduce, con nombres genéricos, la estructura mínima que el
   bot espera en SQL Server. NO contiene datos reales de ninguna empresa.
   Sirve como documentación y para levantar un entorno de pruebas.

   Objetos:
     - Tablas:  Sedes, Empleados, Asistencias, Usuarios
     - Procedimientos: sp_ValidarUsuario, sp_ListarAsistenciaPorFechaSede,
                       sp_ListarxMarcar
   ============================================================================ */

-- CREATE DATABASE AttendanceDB;
-- GO
-- USE AttendanceDB;
-- GO

/* ----------------------------- TABLAS ----------------------------- */

CREATE TABLE Sedes (
    IdSede       INT IDENTITY(1,1) PRIMARY KEY,
    Nombre       NVARCHAR(80)  NOT NULL UNIQUE
);
GO

CREATE TABLE Empleados (
    IdEmpleado   INT IDENTITY(1,1) PRIMARY KEY,
    Documento    NVARCHAR(20)  NOT NULL UNIQUE,   -- DNI / identificador
    Apellido1    NVARCHAR(60)  NOT NULL,
    Apellido2    NVARCHAR(60)  NULL,
    Nombres      NVARCHAR(80)  NOT NULL,
    IdSede       INT NOT NULL FOREIGN KEY REFERENCES Sedes(IdSede)
);
GO

CREATE TABLE Asistencias (
    IdAsistencia BIGINT IDENTITY(1,1) PRIMARY KEY,
    IdEmpleado   INT NOT NULL FOREIGN KEY REFERENCES Empleados(IdEmpleado),
    FEntrada     DATE NOT NULL,            -- fecha de la jornada
    HEntrada     TIME NULL,               -- hora de ingreso (NULL = sin marcar)
    HSalida      TIME NULL,               -- hora de salida  (NULL = sin marcar)
    Estado       NVARCHAR(10) NULL        -- opcional: 'V' (vacaciones), 'DS' (descanso)
);
GO

CREATE TABLE Usuarios (
    IdUsuario    INT IDENTITY(1,1) PRIMARY KEY,
    Usuario      NVARCHAR(50) NOT NULL UNIQUE,
    -- Almacenar SIEMPRE un hash, nunca la contraseña en texto plano.
    ClaveHash    VARBINARY(256) NOT NULL,
    NomCorto     NVARCHAR(80) NOT NULL,
    Activo       BIT NOT NULL DEFAULT 1
);
GO

/* ------------------------- PROCEDIMIENTOS ------------------------- */

/* Valida credenciales. Devuelve una fila con Resultado='OK' y NomCorto
   si las credenciales son válidas; en caso contrario, Resultado='ERROR'. */
CREATE OR ALTER PROCEDURE sp_ValidarUsuario
    @Usuario NVARCHAR(50),
    @Clave   NVARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SELECT
        CASE WHEN u.IdUsuario IS NOT NULL THEN 'OK' ELSE 'ERROR' END AS Resultado,
        u.NomCorto
    FROM Usuarios u
    WHERE u.Usuario = @Usuario
      AND u.Activo  = 1
      AND u.ClaveHash = HASHBYTES('SHA2_256', @Clave);  -- ejemplo; usar salt en producción
END;
GO

/* Lista la asistencia de una sede en un rango de fechas.
   Devuelve una fila por empleado y día (Nombres, FEntrada, HEntrada, HSalida).
   @Documento NULL = todos los empleados de la sede. */
CREATE OR ALTER PROCEDURE sp_ListarAsistenciaPorFechaSede
    @Sede      NVARCHAR(80),
    @Desde     VARCHAR(10),   -- 'dd-MM-yyyy'
    @Hasta     VARCHAR(10),   -- 'dd-MM-yyyy'
    @Documento NVARCHAR(20) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SELECT
        (e.Apellido1 + ' ' + ISNULL(e.Apellido2, '') + ', ' + e.Nombres) AS Nombres,
        a.FEntrada,
        COALESCE(CONVERT(VARCHAR(8), a.HEntrada, 108), a.Estado) AS HEntrada,
        COALESCE(CONVERT(VARCHAR(8), a.HSalida,  108), a.Estado) AS HSalida,
        s.Nombre AS Sede
    FROM Asistencias a
    JOIN Empleados e ON e.IdEmpleado = a.IdEmpleado
    JOIN Sedes     s ON s.IdSede     = e.IdSede
    WHERE s.Nombre = @Sede
      AND a.FEntrada BETWEEN CONVERT(DATE, @Desde, 105) AND CONVERT(DATE, @Hasta, 105)
      AND (@Documento IS NULL OR e.Documento = @Documento)
    ORDER BY e.Apellido1, a.FEntrada;
END;
GO

/* Lista los empleados de una sede que NO tienen marcación de ingreso
   en una fecha dada (para detectar quién no marcó). */
CREATE OR ALTER PROCEDURE sp_ListarxMarcar
    @sede  NVARCHAR(80),
    @Fecha VARCHAR(10)   -- 'yyyy-MM-dd'
AS
BEGIN
    SET NOCOUNT ON;
    SELECT
        (e.Apellido1 + ' ' + ISNULL(e.Apellido2, '') + ', ' + e.Nombres) AS Nombres
    FROM Empleados e
    JOIN Sedes s ON s.IdSede = e.IdSede
    WHERE s.Nombre = @sede
      AND NOT EXISTS (
            SELECT 1 FROM Asistencias a
            WHERE a.IdEmpleado = e.IdEmpleado
              AND a.FEntrada   = CONVERT(DATE, @Fecha, 23)
              AND a.HEntrada IS NOT NULL
      );
END;
GO
