def formatCommandP(commandCode,param):
    commandCode = int(commandCode)
    param = int(param)
    return f"\x1b\\mrk={commandCode}{param:>07}\\"

def formatCommand(commandName,commandCode):
    return f"\x1b\\{commandName}={commandCode}\\"

def formatMrkCommand(commandCode):
    return formatCommand("mrk", commandCode)

def command_setVoicePitch(pitchSetting):
    return formatCommandP(1, pitchSetting)

def command_setVoiceQuality(qualitySetting):
    return formatCommandP(5, qualitySetting)

def command_setSingPitch(delayTicks,pitchInHz): # the format is mrk=2DDDHHHH; D = delay, H = hz
    delayTicks = int(delayTicks)
    pitchInHz = int(pitchInHz)
    if delayTicks < 0 or delayTicks > 999:
        raise ValueError("Delay must be between 0 and 999")
    if pitchInHz < 0 or pitchInHz > 9999:
        raise ValueError("Pitch must be between 0 and 9999")
    return formatCommandP(2, delayTicks*10000 + pitchInHz)

def command_setAccent(accent):
    return formatCommandP(6, accent)

def command_setPitchSmoothing(smoothingMs):
    return formatCommandP(7, smoothingMs)

def command_setBeatSize(bsize):
    return formatCommandP(10, bsize)

def command_setPitchModWidth(mw):
    return formatCommandP(11, mw)

def command_setPitchModRate(mr):
    return formatCommandP(12, mr)

def command_setNextWordLength(length):
    return formatCommandP(15, length)

def command_setEchoGain(eg):
    return formatCommandP(18, eg)

def command_setEchoDelay(ed):
    return formatCommandP(19, ed)

def command_createPause(length):
    return formatCommand("pause",0) + formatCommandP(21,length)


VOICEVOLS = {'useng': 80, 'eueng': 81, 'fr': 89, 'de': 81, 'it': 85, 'es': 83} # from 0x0x8bf9a4 in US, may be different for other region ROMs?

def generateFillerWord(lang='useng'):
    return formatCommand("vol",0) + command_setNextWordLength(1) + " e" + formatCommand("vol",VOICEVOLS.get(lang, 80))

def command_setChorusVoice(voice, ratio):
    if voice == 0:
        return formatCommandP(20, ratio)
    elif voice == 1:
        return formatCommandP(22, ratio)
    elif voice == 2:
        return formatCommandP(23, ratio)
    
def command_setAllChorusVoices(ratio):
    return command_setChorusVoice(0, ratio) + \
           command_setChorusVoice(1, ratio) + \
           command_setChorusVoice(2, ratio)

def command_setChorusVoices(ratio1, ratio2, ratio3):
    return command_setChorusVoice(0, ratio1) + \
           command_setChorusVoice(1, ratio2) + \
           command_setChorusVoice(2, ratio3)

def command_setStretchMode(mode):
    if mode not in [0,1,2,3]:
        raise ValueError("Stretch mode must be 0-3")
    if mode == 0:
        return formatMrkCommand(8) # Whole_Word
    elif mode == 1:
        return formatMrkCommand(9) # Only_Vowel
    elif mode == 2:
        return formatMrkCommand(10) # Only_Top
    elif mode == 3:
        return formatMrkCommand(11) # Only_Last