/* Sustitutos minimos de los drivers RTD de NXP para correr main.c/gripper.c en la PC. */
#ifndef SIM_RTD_H
#define SIM_RTD_H
#include <stdint.h>

typedef uint8_t uint8;
typedef uint16_t uint16;
typedef uint32_t uint32;
typedef uint8_t boolean;
#ifndef TRUE
#define TRUE 1U
#define FALSE 0U
#endif
#define E_OK 0U
#define E_NOT_OK 1U

/* Clock / Port / Dio */
extern const int Clock_Ip_aClockConfig[1];
void Clock_Ip_Init(const int *cfg);
#define NUM_OF_CONFIGURED_PINS_PortContainer_0_BOARD_InitPeripherals 9
extern const int g_pin_mux_InitConfigArr_PortContainer_0_BOARD_InitPeripherals[9];
void Siul2_Port_Ip_Init(uint32 n, const int *cfg);
typedef struct { uint32 MSCR[512]; } SimSiul2;
extern SimSiul2 sim_siul2;
#define IP_SIUL2 (&sim_siul2)
#define SIUL2_MSCR_IBE_MASK (1UL << 19)
#define SIUL2_MSCR_PUE_MASK (1UL << 13)
#define SIUL2_MSCR_PUS_MASK (1UL << 12)
#define PTA_H_HALF 1U
#define PTC_H_HALF 5U
uint8 Siul2_Dio_Ip_ReadPin(uint32 port, uint32 pin);
void Siul2_Dio_Ip_WritePin(uint32 port, uint32 pin, uint8 v);

/* FlexCAN */
#define INST_FLEXCAN_0 0U
#define FLEXCAN_MSG_ID_STD 0U
#define FLEXCAN_IP_SERVICE_TIMEOUT_TYPE 0U
typedef enum { FLEXCAN_STATUS_SUCCESS = 0, FLEXCAN_STATUS_BUSY = 2, FLEXCAN_STATUS_ERROR = 1 }
    Flexcan_Ip_StatusType;
typedef struct { uint32 msg_id_type; uint32 data_length; boolean is_polling; boolean is_remote; }
    Flexcan_Ip_DataInfoType;
typedef struct { uint32 cs; uint32 msgId; uint8 data[64]; uint8 dataLen; } Flexcan_Ip_MsgBuffType;
extern int FlexCAN_State0;
extern const int FlexCAN_Config0;
Flexcan_Ip_StatusType FlexCAN_Ip_Init(uint8 i, int *st, const int *cfg);
Flexcan_Ip_StatusType FlexCAN_Ip_SetStartMode(uint8 i);
Flexcan_Ip_StatusType FlexCAN_Ip_SetRxIndividualMask(uint8 i, uint8 mb, uint32 mask);
Flexcan_Ip_StatusType FlexCAN_Ip_ConfigRxMb(uint8 i, uint8 mb, const Flexcan_Ip_DataInfoType *info,
                                            uint32 id);
Flexcan_Ip_StatusType FlexCAN_Ip_Receive(uint8 i, uint8 mb, Flexcan_Ip_MsgBuffType *buf,
                                         boolean polling);
Flexcan_Ip_StatusType FlexCAN_Ip_SendBlocking(uint8 i, uint8 mb, const Flexcan_Ip_DataInfoType *info,
                                              uint32 id, const uint8 *data, uint32 timeout);
Flexcan_Ip_StatusType FlexCAN_Ip_AbortTransfer(uint8 i, uint8 mb);
void FlexCAN_Ip_MainFunctionRead(uint8 i, uint8 mb);
Flexcan_Ip_StatusType FlexCAN_Ip_GetTransferStatus(uint8 i, uint8 mb);

/* OsIf (1 tick = 1 us) */
uint32 OsIf_MicrosToTicks(uint32 us, uint32 type);
uint32 OsIf_GetCounter(uint32 type);
uint32 OsIf_GetElapsed(uint32 *ref, uint32 type);

/* LPUART */
typedef enum { LPUART_UART_IP_STATUS_SUCCESS = 0, LPUART_UART_IP_STATUS_ERROR = 1 }
    Lpuart_Uart_Ip_StatusType;
typedef enum { LPUART_UART_IP_EVENT_RX_FULL = 0, LPUART_UART_IP_EVENT_TX_EMPTY,
               LPUART_UART_IP_EVENT_END_TRANSFER, LPUART_UART_IP_EVENT_ERROR }
    Lpuart_Uart_Ip_EventType;
extern const int Lpuart_Uart_Ip_xHwConfigPB_6;
void Lpuart_Uart_Ip_Init(uint8 i, const int *cfg);
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_SyncSend(uint8 i, const uint8 *buf, uint32 n, uint32 t);
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_AsyncReceive(uint8 i, uint8 *buf, uint32 n);
Lpuart_Uart_Ip_StatusType Lpuart_Uart_Ip_SetRxBuffer(uint8 i, uint8 *buf, uint32 n);
void UART6_RxCallback(const uint8 HwInstance, const Lpuart_Uart_Ip_EventType Event,
                      const void *UserData);

/* IntCtrl */
extern const int IntCtrlConfig_0;
void IntCtrl_Ip_Init(const int *cfg);

/* eMIOS */
typedef enum { EMIOS_IP_COMMON_STATUS_SUCCESS = 0, EMIOS_IP_COMMON_STATUS_FAIL = 1 }
    Emios_Ip_CommonStatusType;
typedef int Emios_Pwm_Ip_StatusType;
extern const int Emios_Mcl_Ip_Sa_0_Config;
extern const int Emios_Pwm_Ip_Sa_I0_Ch1;
Emios_Ip_CommonStatusType Emios_Mcl_Ip_Init(uint8 i, const int *cfg);
void Emios_Mcl_Ip_ConfigureGlobalTimebase(uint8 i, uint8 v);
void Emios_Pwm_Ip_InitChannel(uint8 i, const int *cfg);
Emios_Pwm_Ip_StatusType Emios_Pwm_Ip_SetDutyCycle(uint8 i, uint8 ch, uint16 duty);

/* ADC */
#define ADCHWUNIT_0_INSTANCE 0U
typedef enum { ADC_SAR_IP_STATUS_SUCCESS = 0, ADC_SAR_IP_STATUS_ERROR = 1 } Adc_Sar_Ip_StatusType;
#define ADC_SAR_IP_CONV_CHAIN_NORMAL 0U
#define ADC_SAR_IP_NOTIF_FLAG_NORMAL_ENDCHAIN (1U)
extern const int AdcHwUnit_0;
Adc_Sar_Ip_StatusType Adc_Sar_Ip_Init(uint32 i, const int *cfg);
Adc_Sar_Ip_StatusType Adc_Sar_Ip_DoCalibration(uint32 i);
void Adc_Sar_Ip_StartConversion(uint32 i, uint32 chain);
uint32 Adc_Sar_Ip_GetStatusFlags(uint32 i);
void Adc_Sar_Ip_ClearStatusFlags(uint32 i, uint32 mask);
uint16 Adc_Sar_Ip_GetConvData(uint32 i, uint32 ch);

/* DWT */
volatile uint32_t *sim_cyccnt(void);
extern volatile uint32_t sim_dwt_ctrl, sim_demcr, sim_lar;

#endif
