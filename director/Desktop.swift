import SwiftUI
import AVKit

struct ReviewMovie: NSViewRepresentable {
    let player:AVPlayer
    func makeNSView(context:Context)->AVPlayerView {
        let view=AVPlayerView()
        view.controlsStyle = .inline
        return view
    }
    func updateNSView(_ view:AVPlayerView,context:Context) {
        if view.player !== player {view.player=player}
    }
}

struct Cue: Codable, Identifiable {
    var start,end,design:Int
    var seconds:Double
    var original,text,sound:String
    var alternative:String?
    var flag:Bool
    var id:Int {start}
}
struct Patch: Codable {
    var rows:[Cue]
    var seconds:Double
    var mode:String
}
let root=Bundle.main.bundleURL.deletingLastPathComponent()
let files=FileManager.default
func defaultFile(_ name:String)->String {
    let path=root.appendingPathComponent("defaults/"+name).path
    return files.fileExists(atPath:path) ? path : ""
}
func runPython(_ args:[String]) throws -> Data {
    let p=Process()
    p.executableURL=root.appendingPathComponent(".venv/bin/python")
    p.currentDirectoryURL=root
    p.arguments=args
    var env=ProcessInfo.processInfo.environment
    env["MODEL"]=try String(contentsOf:root.appendingPathComponent(".model"),encoding:.utf8).trimmingCharacters(in:.whitespacesAndNewlines)
    env["DIRECTOR_HW"]="1"
    p.environment=env
    let pipe=Pipe()
    p.standardOutput=pipe
    p.standardError=pipe
    try p.run()
    let data=pipe.fileHandleForReading.readDataToEndOfFile()
    p.waitUntilExit()
    if p.terminationStatus != 0 {
        throw NSError(domain:"Director",code:1,userInfo:[NSLocalizedDescriptionKey:String(decoding:data.suffix(340),as:UTF8.self)])
    }
    return data
}
func choose(_ folder:Bool=false) -> String? {
    let panel=NSOpenPanel()
    panel.canChooseDirectories=folder
    panel.canChooseFiles = !folder
    return panel.runModal() == .OK ? panel.url?.path : nil
}
func child(_ dir:String,_ name:String)->String {
    URL(fileURLWithPath:dir).appendingPathComponent(name).path
}
struct Studio: View {
    @State var input=""
    @State var voice=""
    @State var profile=defaultFile("profile.json")
    @State var book=defaultFile("terms.json")
    @State var pdf=""
    @State var fx=defaultFile("fx")
    @State var length="60"
    @State var package=""
    @State var status="영상을 선택하거나 기존 결과 폴더를 여세요."
    @State var query=""
    @State var rows:[Cue]=[]
    @State var selected:Int?
    @State var secondPass=true
    @State var allowFX=false
    @State var busy=false
    @State var flagOnly=false
    @State var recording=false
    @State var seconds=0
    @State var player=AVPlayer()
    var filtered:[Cue] {rows.filter{(!flagOnly || $0.flag) && (query.isEmpty || $0.text.localizedCaseInsensitiveContains(query))}}
    func picker(_ name:String,_ path:Binding<String>,folder:Bool=false)->some View {
        HStack {
            Button(name){if let file=choose(folder){path.wrappedValue=file}}.frame(width:86,alignment:.leading)
            Text(path.wrappedValue.isEmpty ? "선택 안 함" : URL(fileURLWithPath:path.wrappedValue).lastPathComponent).lineLimit(1).truncationMode(.middle).foregroundStyle(.secondary).help(path.wrappedValue)
            Spacer()
            if !path.wrappedValue.isEmpty {Button("×"){path.wrappedValue=""}.buttonStyle(.plain)}
        }
    }
    func task(_ args:[String],then:@escaping (Data)throws->Void){
        busy=true
        recording=false
        player.pause()
        status="처리 중 · "+args[0]+"  /  창을 닫지 마세요"
        DispatchQueue.global().async {
            let result=Result{try runPython(args)}
            DispatchQueue.main.async {
                busy=false
                do{try then(result.get())}catch{status=error.localizedDescription}
            }
        }
    }
    func load(_ path:String){
        task(["desktop.py","load",path]){data in
            rows=try JSONDecoder().decode([Cue].self,from:data)
            selected=rows.first?.id;query="";flagOnly=false;seconds=0
            package=path
            player=AVPlayer(url:URL(fileURLWithPath:child(path,"preview.mp4")))
            status="원본 미리보기 · 수정 후 영상 반영은 새 렌더를 사용하세요."
        }
    }
    func start(){
        guard let n=Double(length),n>0,n.isFinite,!input.isEmpty,let dir=choose(true) else{return}
        let out=child(dir,"Director-"+UUID().uuidString.prefix(8))
        var args=["studio.py",input,out,"--seconds",length]
        for (key,path) in [("--voice",voice),("--terms",book),("--pdf",pdf),("--fx",fx),("--profile",profile)] where !path.isEmpty {args += [key,path]}
        if !allowFX || voice.isEmpty || fx.isEmpty {args.append("--mute")}
        if secondPass {args.append("--relisten")}
        task(args){_ in load(out)}
    }
    func save(_ render:Bool){
        guard let dir=choose(true) else{return}
        let out=child(dir,"Revision-"+UUID().uuidString.prefix(8))
        let patch=URL(fileURLWithPath:out+".json")
        do {
            try JSONEncoder().encode(Patch(rows:rows,seconds:Double(seconds),mode:"desktop")).write(to:patch,options:.withoutOverwriting)
            var args=["desktop.py",render ? "render":"save",package,patch.path,out]
            if !fx.isEmpty {args.append(fx)}
            task(args){_ in
                status="저장 완료 · "+out
                if render {load(child(out,"Program"))}
            }
        }catch{status=error.localizedDescription}
    }
    var body:some View {
        VStack(alignment:.leading,spacing:14){
            HStack {
                Image(systemName:"waveform.circle.fill").font(.largeTitle).foregroundStyle(.mint)
                Text("DIRECTOR  /  04").font(.title2.bold())
                Spacer()
                Button("결과 폴더 열기"){if let dir=choose(true){load(dir)}}
                Button("Premiere 26 패널 위치"){NSWorkspace.shared.activateFileViewerSelecting([root.appendingPathComponent("Director26.ccx")])}
            }
            Divider()
            HStack(alignment:.top,spacing:20){
                VStack(alignment:.leading,spacing:12){
                    Text("01   소스와 연출").font(.headline)
                    picker("클린 영상",$input)
                    picker("대사 WAV",$voice)
                    picker("프로필",$profile)
                    picker("용어집",$book)
                    picker("디자인 PDF",$pdf)
                    picker("효과음",$fx,folder:true)
                    Toggle("저신뢰 구간 다시 받아쓰기",isOn:$secondPass)
                    Toggle("시험용 효과음 자동 배치",isOn:$allowFX)
                    HStack{Text("처리 길이");TextField("초",text:$length);Text("초")}
                    Text("별도 대사와 효과음 폴더 필요 · 타점 수동 검수 필수").font(.caption).foregroundStyle(.secondary)
                    Button("새 작업 · 저장 위치 선택"){start()}.buttonStyle(.borderedProminent).disabled(input.isEmpty || (Double(length) ?? 0)<=0)
                    Divider()
                    Text("02   검수 시간").font(.headline)
                    HStack{Text(String(format:"%02d:%02d",seconds/60,seconds%60)).monospacedDigit();Button(recording ? "일시정지":"기록 시작"){recording.toggle()}.disabled(rows.isEmpty)}
                    Text("창 활성 시간만 기록 · 휴식 시 일시정지").font(.caption).foregroundStyle(.secondary)
                    Spacer()
                }.frame(width:238)
                VStack(alignment:.leading){
                    ReviewMovie(player:player).aspectRatio(16/9,contentMode:.fit).background(.black)
                    HStack{TextField("자막 검색",text:$query);Toggle("경고만",isOn:$flagOnly);Text("\(filtered.count) / \(rows.count)").monospacedDigit()}
                    List(filtered,selection:$selected){c in
                        HStack{Text(String(format:"%02d:%02d",Int(c.seconds)/60,Int(c.seconds)%60)).monospacedDigit().foregroundStyle(c.flag ? Color.orange : Color.mint);Text(c.text).lineLimit(1)}
                    }.onChange(of:selected){id in
                        if let cue=rows.first(where:{$0.id==id}){player.seek(to:CMTime(seconds:cue.seconds,preferredTimescale:30000),toleranceBefore:.zero,toleranceAfter:.zero)}
                    }
                    if let i=rows.firstIndex(where:{$0.id==selected}){
                        if let alt=rows[i].alternative {Button("다시 듣기 후보 · "+alt){rows[i].text=alt}}
                        TextField("자막",text:$rows[i].text).font(.title3)
                        HStack{
                            Picker("디자인",selection:$rows[i].design){ForEach(1...5,id:\.self){Text("\($0)")}}
                            Picker("효과음",selection:$rows[i].sound){ForEach(["off","low","mid","high"],id:\.self){Text($0)}}
                            Button("원문"){rows[i].text=rows[i].original}
                        }
                    }
                    HStack{
                        Button("CSV + SRT 저장"){save(false)}
                        Button("새 렌더"){save(true)}.buttonStyle(.borderedProminent)
                    }.disabled(rows.isEmpty)
                }
            }
            HStack{if busy {ProgressView().controlSize(.small)};Text(status).font(.callout).lineLimit(3).textSelection(.enabled)}
        }.padding(22).frame(minWidth:820,minHeight:740).disabled(busy).tint(.mint).preferredColorScheme(.dark)
        .onReceive(Timer.publish(every:1,on:.main,in:.common).autoconnect()){_ in if recording && NSApp.isActive {seconds+=1}}
        .onAppear{if let path=ProcessInfo.processInfo.environment["DIRECTOR_PACKAGE"] {load(path)}}
    }
}
@main struct Desktop {
    static func main(){
        umask(0o077)
        let app=NSApplication.shared
        app.setActivationPolicy(.regular)
        let window=NSWindow(contentRect:NSRect(x:0,y:0,width:880,height:820),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title="Director Studio 4"
        window.contentView=NSHostingView(rootView:Studio())
        let x=ProcessInfo.processInfo.environment["DIRECTOR_DISPLAY_X"].flatMap{Double($0)}
        if let screen=NSScreen.screens.first(where:{s in x.map{abs(s.frame.minX-$0)<1} ?? s.frame.contains(NSEvent.mouseLocation)}) {
            let f=screen.visibleFrame
            window.setFrameOrigin(NSPoint(x:f.midX-window.frame.width/2,y:f.midY-window.frame.height/2))
        }
        window.isReleasedWhenClosed=false
        let menu=NSMenu()
        let edit=NSMenu(title:"Edit")
        for (title,key,sel) in [("Cut","x","cut:"),("Copy","c","copy:"),("Paste","v","paste:"),("Select All","a","selectAll:"),("Undo","z","undo:")] {
            edit.addItem(withTitle:title,action:Selector(sel),keyEquivalent:key)
        }
        let first=NSMenuItem(); menu.addItem(first);first.submenu=NSMenu(title:"Director")
        let second=NSMenuItem();menu.addItem(second);second.submenu=edit
        app.mainMenu=menu
        _ = NotificationCenter.default.addObserver(forName:NSWindow.willCloseNotification,object:window,queue:.main){_ in NSApp.terminate(nil)}
        window.makeKeyAndOrderFront(nil)
        app.run()
    }
}
