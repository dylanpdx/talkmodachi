from flask import Flask, request, jsonify, send_file, send_from_directory
from io import BytesIO
import citra,utils
from flask_cors import CORS
import newSongConverter
import pykakasi
from miitomo import ttsMiitomo
from ttsCommands import formatCommand

if __name__ != '__main__':
    citra.CITRA_PORT = utils.findFreePort()

import tts

app = Flask(__name__,static_folder="web/",static_url_path="")
CORS(app)

def langToId(lang):
    if lang == 'useng':
        return 1
    elif lang == 'eueng':
        return 1
    elif lang == 'es':
        return 5
    elif lang == 'de':
        return 3
    elif lang == 'fr':
        return 2
    elif lang == 'it':
        return 4
    else:
        return 1

def sing():
    # get body
    data = request.get_json()

    
    if not data or 'notes' not in data or data['notes'] is None:
        return jsonify({'error': 'Missing notes parameter'}), 400 # todo update this
    
    pitch = int(request.args.get('pitch', 50))
    speed = int(request.args.get('speed', 50))
    quality = int(request.args.get('quality', 50))
    tone = int(request.args.get('tone', 50))
    accent = int(request.args.get('accent', 50))
    intonation = int(request.args.get('intonation', 1))
    intonation = intonation - 1 # convert to 0-based index
    engine = request.args.get('eng', 'tl')
    lang=data.get('lang','useng')

    if (lang == "jp"):
        return jsonify({'error': 'Unsupported language/engine combo'}), 400

    if engine != "tl":
        return jsonify({'error': 'not supported yet'}), 400
    
    data = newSongConverter.convertSongToTTS(data)

    if engine == "tl":
        return ttsCitra(data,lang,pitch,speed,quality,tone,accent,intonation)
    return jsonify({'error': 'not supported yet'}), 400

def ttsCitra(text,lang,pitch,speed,quality,tone,accent,intonation):
    formatted_text = text
    langId = langToId(lang)
    match lang:
        case 'useng':
            romName = 'US'
        case 'jp':
            romName = "JP"
        case 'kr':
            romName = "KR"
        case _:
            romName = "EU"
    try:
        if __name__ != '__main__':
            tts.startEmulator(romName, langId)
        else:
            tts.setRom(romName)
            tts.waitForStatus(1,setLanguage=langId)
        audio_data = None
        if "<lyric" not in text:
            # Generate audio from text using the tts module
            audio_data = tts.generateText(formatted_text, pitch, speed, quality, tone, accent, intonation,langId)
        else:
            formatted_text = formatted_text.replace("\n","").replace("\t","").strip()
            audio_data = tts.singText(formatted_text, pitch, speed, quality, tone, accent, intonation, langId)

        if audio_data is None:
            raise ValueError("No audio data generated")

        # Create a BytesIO object to serve the audio data
        audio_buffer = BytesIO(audio_data)
        audio_buffer.seek(0)
        
        # Return the audio file
        return send_file(
            audio_buffer,
            mimetype='audio/wav',
            as_attachment=True,
            download_name='speech.wav'
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    finally:
        if __name__ != '__main__':
            tts.killEmulator()

supportedLangs={
    "tl":['useng', 'eueng', 'es', 'de', 'fr', 'it', 'kr'],
    "tc":["jp"],
    "mt":['useng', 'eueng', 'es', 'de', 'fr', 'it', 'kr','jp', 'cafr', 'mxes', 'nl', 'ru', 'pt', 'ptbr'],
    "ltd":[]
}

@app.route('/tts', methods=['GET','POST'])
def text_to_speech():

    if request.method == 'POST':
        return sing() # Bypass default TTS and use sing function

    data = {
        'text': request.args.get('text', None),
        'pitch': request.args.get('pitch', 50),
        'speed': request.args.get('speed', 50),
        'quality': request.args.get('quality', 50),
        'tone': request.args.get('tone', 50),
        'accent': request.args.get('accent', 50),
        'intonation': request.args.get('intonation', 1),
        'lang': request.args.get('lang', 'useng'),  # Default to US English
        'eng': request.args.get('eng', 'tl') # tl, tc, mt, ltd
    }

    if (data['lang'] not in supportedLangs.get(data['eng'], [])):
        return jsonify({'error': 'Unsupported language/engine combo'}), 400

    limit = 2000
    if data['lang'] == "jp" and data['eng'] == "tc":
        limit = 1024 # technical limitation of the engine?
    
    if not data or 'text' not in data or data['text'] is None:
        return jsonify({'error': 'Missing text parameter'}), 400
    
    if data['lang'] == "jp" and data['eng'] == "tc":
        k = pykakasi.kakasi()
        converted = k.convert(data['text'])
        data['text'] = ""
        for result in converted:
            data['text']+=result["kana"]

    if len(data['text']) > limit:
        return jsonify({'error': 'Text too long'}), 400
    text = data['text'].replace('\n', '')
    
    # Extract voice parameters (with defaults if not provided)
    pitch = int(data.get('pitch', 50))
    speed = int(data.get('speed', 50))
    quality = int(data.get('quality', 50))
    tone = int(data.get('tone', 50))
    accent = int(data.get('accent', 50))
    intonation = int(data.get('intonation', 1))
    
    # Validate
    if not (0 <= pitch <= 100 and 0 <= speed <= 100 and 0 <= quality <= 100 and 
            0 <= tone <= 100 and 0 <= accent <= 100 and intonation in [1, 2, 3, 4]):
        return jsonify({'error': 'Invalid parameter values'}), 400
    intonation = intonation - 1 # convert to 0-based index

    if data['eng'] in ["tl","tc"]:
        return ttsCitra(text,data['lang'],pitch,speed,quality,tone,accent,intonation)
    elif data['eng'] == "mt":
        text = text.replace("!","!"+formatCommand("eos",1)) # fix for #24
        return ttsMiitomo(text,data['lang'],pitch,speed,quality,tone,accent,intonation)
    else:
        return jsonify({'error': 'unknown engine'}), 400

@app.route('/sing/', methods=['GET'])
def sing_web():
    return send_from_directory("web/sing",'index.html')

if __name__ == '__main__':
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=False)