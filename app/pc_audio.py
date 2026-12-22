"""Il volume vero del PC (Windows): si legge, si imposta e si rilegge, cosi' Jack dice un numero che ha visto.

Prima si premevano i tasti multimediali (50 volte giu', poi su fino al valore) e si rispondeva «Volume al 30%» senza averlo
letto; e «muto» era un interruttore («silenziato, o riattivato se era gia' muto»: 22/12/2026). Si usa l'audio di Windows
(IAudioEndpointVolume) con comtypes, che dentro Jack.exe c'e' gia' per leggere le finestre. Se non si puo' (nessuna uscita
audio, componente che manca) si alza ErroreAudio e pc_strumenti ripiega sui tasti."""
from __future__ import annotations


class ErroreAudio(Exception):
    pass


def _uscita():
    """L'uscita audio che si sente adesso, come oggetto di Windows. Separata per le prove."""
    try:
        import ctypes
        from ctypes import POINTER, c_float, c_int, c_uint32, c_void_p

        import comtypes
        from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

        class Volume(IUnknown):  # IAudioEndpointVolume: i metodi nell'ordine di Windows, anche quelli che non si usano
            _iid_ = GUID("{5CDF2C82-841E-4546-9722-0CF74078229A}")
            _methods_ = [
                COMMETHOD([], HRESULT, "RegisterControlChangeNotify", (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "UnregisterControlChangeNotify", (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "GetChannelCount", (["out"], POINTER(c_uint32), "n")),
                COMMETHOD([], HRESULT, "SetMasterVolumeLevel", (["in"], c_float, "db"), (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "SetMasterVolumeLevelScalar", (["in"], c_float, "v"), (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "GetMasterVolumeLevel", (["out"], POINTER(c_float), "db")),
                COMMETHOD([], HRESULT, "GetMasterVolumeLevelScalar", (["out"], POINTER(c_float), "v")),
                COMMETHOD([], HRESULT, "SetChannelVolumeLevel", (["in"], c_uint32, "n"), (["in"], c_float, "db"), (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "SetChannelVolumeLevelScalar", (["in"], c_uint32, "n"), (["in"], c_float, "v"), (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "GetChannelVolumeLevel", (["in"], c_uint32, "n"), (["out"], POINTER(c_float), "db")),
                COMMETHOD([], HRESULT, "GetChannelVolumeLevelScalar", (["in"], c_uint32, "n"), (["out"], POINTER(c_float), "v")),
                COMMETHOD([], HRESULT, "SetMute", (["in"], c_int, "si"), (["in"], c_void_p, "x")),
                COMMETHOD([], HRESULT, "GetMute", (["out"], POINTER(c_int), "si"))]

        class Dispositivo(IUnknown):  # IMMDevice
            _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
            _methods_ = [COMMETHOD([], HRESULT, "Activate", (["in"], POINTER(GUID), "iid"), (["in"], c_uint32, "ctx"),
                                   (["in"], c_void_p, "p"), (["out"], POINTER(POINTER(IUnknown)), "o"))]

        class Elenco(IUnknown):  # IMMDeviceEnumerator
            _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            _methods_ = [COMMETHOD([], HRESULT, "EnumAudioEndpoints", (["in"], c_uint32, "f"), (["in"], c_uint32, "m"),
                                   (["out"], POINTER(POINTER(IUnknown)), "d")),
                         COMMETHOD([], HRESULT, "GetDefaultAudioEndpoint", (["in"], c_uint32, "f"), (["in"], c_uint32, "r"),
                                   (["out"], POINTER(POINTER(Dispositivo)), "d"))]

        comtypes.CoInitialize()  # ogni filo che usa Windows cosi' deve presentarsi
        elenco = comtypes.CoCreateInstance(GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), interface=Elenco,
                                           clsctx=comtypes.CLSCTX_INPROC_SERVER)
        d = elenco.GetDefaultAudioEndpoint(0, 1)  # quello da cui esce il suono
        return d.Activate(ctypes.byref(Volume._iid_), comtypes.CLSCTX_ALL, None).QueryInterface(Volume)
    except Exception as exc:  # noqa: BLE001 - nessuna uscita audio, componente che manca
        raise ErroreAudio(str(exc)) from exc


def leggi() -> tuple[int, bool]:
    """(volume da 0 a 100, se e' muto)."""
    u = _uscita()
    try:
        return round(u.GetMasterVolumeLevelScalar() * 100), bool(u.GetMute())
    except Exception as exc:  # noqa: BLE001
        raise ErroreAudio(str(exc)) from exc


def imposta(percento: int | None = None, muto: bool | None = None) -> tuple[int, bool]:
    """Cambia volume e/o muto e ritorna quello che si legge DOPO."""
    u = _uscita()
    try:
        if percento is not None:
            u.SetMasterVolumeLevelScalar(max(0, min(100, int(percento))) / 100, None)
        if muto is not None:
            u.SetMute(1 if muto else 0, None)
        return round(u.GetMasterVolumeLevelScalar() * 100), bool(u.GetMute())
    except Exception as exc:  # noqa: BLE001
        raise ErroreAudio(str(exc)) from exc
