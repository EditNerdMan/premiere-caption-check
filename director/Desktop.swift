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
    var alternative,speaker,situation:String?
    var proposal:Int?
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
    p.executableURL=root.appendingPathComponent(args.first=="writer.py" ? "defaults/llm/bin/python":".venv/bin/python")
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
struct Vote: Codable,Identifiable {
    let id:Int
    let at:Double
    let original:String
    var text:String
    let source:String
    var state:String
}
struct SoundNote: Codable {let at:Double;let why:String}
struct VotePanel:View {
    let path:String
    @Binding var open:Bool
    @State var rows:[Vote]=[]
    @State var drafts:[String]=[]
    @State var sound:[SoundNote]=[]
    @State var movie=AVPlayer()
    @State var message=""
    @State var busy=false
    @State var filter=false
    func url(_ name:String)->URL{ URL(fileURLWithPath:path).appendingPathComponent(name) }
    func seek(_ t:Double){
        movie.seek(to:CMTime(seconds:max(t-0.5,0),preferredTimescale:600))
        movie.play()
    }
    func vote(_ id:Int,_ state:String){
        var copy=rows
        let value=drafts[id].trimmingCharacters(in:.whitespacesAndNewlines)
        if state=="accept" && (value.isEmpty || value.count>45){message="1~45자로 입력하세요";return}
        copy[id].text=state=="accept" ? value:copy[id].original
        copy[id].state=state=="accept" && value != copy[id].original ? "edit":state
        do{
            try JSONEncoder().encode(copy).write(to:url("votes.json"),options:.atomic)
            rows=copy;drafts[id]=copy[id].text;message="저장됨 · 미리보기는 제안 원본입니다"
        }catch{message=error.localizedDescription}
    }
    func render(){
        let dest=url("Approved-"+UUID().uuidString).path
        busy=true;movie.pause();message="선택한 자막으로 출력 중"
        DispatchQueue.global().async {
            let result=Result{try runPython(["operator_review.py","approved",path,dest])}
            DispatchQueue.main.async {
                busy=false
                switch result {
                case .success:message="승인본 출력 완료";NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath:dest+"/DirectorMix.xml")])
                case .failure(let error):message=error.localizedDescription
                }
            }
        }
    }
    var body:some View {
        let reviewed=rows.filter{$0.state != "pending"}.count
        let accepted=rows.filter{$0.state=="accept" || $0.state=="edit"}.count
        return VStack(alignment:.leading,spacing:10){
            HStack{
                Text("연출 검토").font(.title2.bold())
                Text("채택 \(accepted) / 검토 \(reviewed) · 미검토 \(rows.count-reviewed)")
                if reviewed>0 {Text(String(format:"%.1f%%",Double(accepted)*100/Double(reviewed)))}
                Spacer()
                Button("폴더"){NSWorkspace.shared.open(url(""))}
                Button("닫기"){movie.pause();open=false}
            }
            ReviewMovie(player:movie).frame(height:320)
            Picker("",selection:$filter){Text("상황 자막 \(rows.count)").tag(false);Text("효과음 \(sound.count) · 미삽입").tag(true)}.pickerStyle(.segmented)
            if filter {
                List(sound.indices,id:\.self){i in
                    HStack{Button(String(format:"%.2f s",sound[i].at)){seek(sound[i].at)};Text(sound[i].why)}
                }
            } else {
                if rows.isEmpty {Text("제안할 상황 자막이 없습니다. 효과음 탭에서 판단을 확인하세요.")}
                ScrollView{
                    LazyVStack(alignment:.leading){
                        ForEach(rows.indices,id:\.self){i in
                            HStack{
                                Button(String(format:"%.2f s",rows[i].at)){seek(rows[i].at)}
                                TextField("자막",text:$drafts[i])
                                Text(["pending":"미검토","accept":"채택","edit":"수정 채택","reject":"기각"][rows[i].state] ?? "")
                                Button("채택"){vote(i,"accept")}
                                Button("기각"){vote(i,"reject")}
                                Button("초기화"){vote(i,"pending")}
                            }
                            Text(rows[i].source).foregroundStyle(.secondary)
                            Divider()
                        }
                    }
                }.frame(minHeight:120)
            }
            HStack{
                Text(message).lineLimit(2)
                Spacer()
                Button("저장된 채택분 출력"){render()}.disabled(accepted==0 || drafts != rows.map{$0.text})
            }
        }.padding(20).frame(width:800,height:710).disabled(busy).interactiveDismissDisabled()
        .onAppear{
            do {
                rows=try JSONDecoder().decode([Vote].self,from:Data(contentsOf:url("votes.json")))
                drafts=rows.map{$0.text}
                sound=try JSONDecoder().decode([SoundNote].self,from:Data(contentsOf:url("sound.json")))
                movie=AVPlayer(url:url("Draft/Watch.mp4"))
                message="문구를 바꾸면 채택을 눌러 저장하세요"
            } catch {message=error.localizedDescription;rows=[]}
        }
    }
}
struct Studio: View {
    @State var reviewPath=""
    @State var reviewing=false
    @State var dryTrack=false
    @State var seriesLock=""
    func learnReview(){
        guard let source=choose(true) else{return}
        let dest=child(source,"Personal-"+UUID().uuidString+".json")
        let args=["operator_review.py","learn",source,dest]+(seriesLock.isEmpty ? []:[seriesLock])
        task(args){_ in
            seriesLock=dest
            status="개인 설정 적용 · 다음 실행에는 이 파일을 선택하세요 · "+dest
        }
    }
    func launchReview(_ src:String) {
        let dest=URL(fileURLWithPath:src).deletingLastPathComponent().appendingPathComponent("Review-"+UUID().uuidString).path
        let args=["operator_review.py","draft",src,dest]+(dryTrack ? ["--dry-dialogue"]:[])+(seriesLock.isEmpty ? []:["--series",seriesLock])
        task(args){_ in reviewPath=dest;status="연출 검토 준비 완료";reviewing=true}
    }

    @State var input=""
    @State var voice=""
    @State var ambience=""
    @State var music=""
    @State var roster=""
    @State var genre="variety"
    @State var profile=defaultFile("profile.json")
    @State var book=defaultFile("terms.json")
    @State var pdf=""
    @State var timing=defaultFile("timing.json")
    @State var styles=defaultFile("styles.json")
    @State var fx=defaultFile("fx")
    @State var length="60"
    @State var package=""
    @State var status="영상을 선택하거나 기존 결과 폴더를 여세요."
    @State var query=""
    @State var rows:[Cue]=[]
    @State var selected:Int?
    @State var secondPass=true
    @State var allowFX=false
    @State var conform=false
    @State var roughcut=true
    @State var approvedStyles=""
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
            selected=nil;query="";flagOnly=false;seconds=0
            package=path
            player=AVPlayer(url:URL(fileURLWithPath:child(path,files.fileExists(atPath:child(path,"monitor.mp4")) ? "monitor.mp4":"preview.mp4")))
            status="검토 대상 "+String(rows.filter{$0.flag}.count)+"개 · 주황색 항목을 확인한 후 새 렌더로 출력하세요."
        }
    }
    func writeScript(){
        let target=child(package,"writer-ai.txt")
        if files.fileExists(atPath:target){NSWorkspace.shared.open(URL(fileURLWithPath:target));return}
        let model=defaultFile("model")
        guard !model.isEmpty,!defaultFile("llm/bin/python").isEmpty else{status="로컬 작가 모델 미설치 · 기본 대본은 결과 폴더에 있습니다.";return}
        task(["writer.py",package,model]){_ in status="작가 초안 완성 · 원음과 대조하세요.";NSWorkspace.shared.open(URL(fileURLWithPath:target))}
    }
    func renderSound(){
        guard let file=choose(),let dir=choose(true) else{return}
        let out=child(dir,"Sound-"+UUID().uuidString.prefix(8))
        task(["soundstage.py",package,fx,file,out]){_ in status="승인 효과음 출력 · "+out}
    }
    func guide(_ render: Bool){
        guard let file=choose() else{return}
        var args=["spotting.py",package,file]
        if render {
            guard let dir=choose(true) else{return}
            args.append(child(dir,"Approved-"+UUID().uuidString.prefix(8)))
        }
        let dest=render ? args.last! : child(package,"guide.csv")
        task(args){ _ in
            status=render ? "승인한 효과음 출력 · "+dest : "guide.csv의 approved 열을 검토하세요. 1은 승인, 0은 제외입니다."
            NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath:dest)])
        }
    }
    func train(){
        guard let approved=choose(),let dir=choose(true) else{return}
        let out=child(dir,"Profile-"+UUID().uuidString.prefix(8)+".json")
        let source=child(package,"profile.json")
        task(["feedback.py",source,child(package,"edit.csv"),approved,out]){_ in profile=out;status="새 프로필 저장 · "+out}
    }
    func start(){
        guard let duration=Double(length),duration.isFinite,duration>0,duration<=7200 else {status="처리 길이를 0초 초과 7200초 이하로 입력하세요.";return}
        if !music.isEmpty && voice.isEmpty {status="배경음 믹싱에는 분리된 대사 WAV가 필요합니다.";return}
        guard let n=Double(length),n>0,n.isFinite,!input.isEmpty,let dir=choose(true) else{return}
        let out=child(dir,"Director-"+UUID().uuidString.prefix(8))
        var args=["studio.py",input,out,"--seconds",length,"--genre",genre]
        for (key,path) in [("--rhythm",timing),("--styles",styles),("--voice",voice),("--music",music),("--ambience",ambience),("--roster",roster),("--terms",book),("--pdf",pdf),("--fx",fx),("--profile",profile)] where !path.isEmpty {args += [key,path]}
        if conform && !voice.isEmpty {args.append("--conform")}
        if !approvedStyles.isEmpty {args += ["--review-styles",approvedStyles]}
        if roughcut {args.append("--roughcut")}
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
    var sideBar: some View {
        ScrollView {
                VStack(alignment:.leading,spacing:12){
                    Text("01   소스와 연출").font(.headline)
                    Picker("장르",selection:$genre){Text("예능").tag("variety");Text("다큐").tag("documentary");Text("인터뷰").tag("interview")}
                    picker("가편 영상",$input)
                    if !input.isEmpty {
                        Button("영상 전체 길이 적용"){
                            let duration=AVURLAsset(url:URL(fileURLWithPath:input)).duration.seconds
                            if duration.isFinite && duration>0 && duration<=7200 {
                                length=String(Int(ceil(duration)))
                                status="전체 구간을 선택했습니다. 새 작업을 눌러 결과 저장 위치를 선택하세요."
                            } else {status="두 시간 이내 구간을 초 단위로 입력하세요."}
                        }
                    }
                    picker("대사 WAV",$voice)
                    Button("영상·대사 싱크 진단") {
                        guard let dir=choose(true) else {return}
                        let dest=child(dir,"Alignment-"+UUID().uuidString+".json")
                        task(["align.py",input,voice,dest]) { data in
                            status=String(decoding:data,as:UTF8.self)
                            NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath:dest)])
                        }
                    }.disabled(input.isEmpty || voice.isEmpty || busy)
                    Toggle("초벌 연출 · 상황 자막과 효과음 후보",isOn:$roughcut)
                    Toggle("대사 싱크 자동 보정",isOn:$conform).disabled(voice.isEmpty)
                    if conform {Text("불확실 구간은 가편 소리 유지 · 추가 믹싱 제한").font(.caption)}
                    picker("승인 스타일",$approvedStyles)
                    picker("배경음 WAV",$music)
                    picker("현장음 WAV",$ambience)
                    picker("화자 시간표",$roster)
                    picker("프로필",$profile)
                    picker("용어집",$book)
                    picker("디자인 PDF",$pdf)
                    picker("학습 스타일",$styles)
                    picker("연출 타이밍",$timing)
                    picker("효과음",$fx,folder:true)
                    Toggle("저신뢰 구간 다시 받아쓰기",isOn:$secondPass)
                    Toggle("시험용 효과음 자동 배치",isOn:$allowFX)
                    HStack{Text("처리 길이");TextField("초",text:$length);Text("초")}
                    Text("별도 대사와 효과음 폴더 필요 · 타점 수동 검수 필수").font(.caption).foregroundStyle(.secondary)
                    Button("승인한 CSV로 프로필 학습"){train()}.disabled(profile.isEmpty || package.isEmpty)
                    Button("새 작업 · 저장 위치 선택"){start()}.buttonStyle(.borderedProminent).disabled(input.isEmpty || (Double(length) ?? 0)<=0)
                    Divider()
                    Text("02   작가 · 음향감독").font(.headline)
                    HStack{Button("구성안"){NSWorkspace.shared.open(URL(fileURLWithPath:package).appendingPathComponent("desk.txt"))};Button("AI 원고"){writeScript()};Button("결과 폴더"){NSWorkspace.shared.open(URL(fileURLWithPath:package))}}.disabled(package.isEmpty)
                    Button("네이티브 자막 · 연출 파일 보기"){
                        let urls=["writer-cues.srt","roughcut-fx.json","conform.json","alignment.json","Native.xml","captions.srt","approval.json"].map{URL(fileURLWithPath:child(package,$0))}.filter{files.fileExists(atPath:$0.path)}
                        if urls.isEmpty {status="초벌 연출을 켜고 새 작업을 시작하세요."}
                        else {NSWorkspace.shared.activateFileViewerSelecting(urls)}
                    }.disabled(package.isEmpty)
                    Button("디자인 구조 · PDF PSD MOGRT"){if let file=choose(),let dir=choose(true){let dest=child(dir,"Design-"+UUID().uuidString+".json");task(["producer.py",file,dest]){_ in status=dest}}}
                    Button("자료 대조 · 출처 JSON 선택"){if let file=choose(){task(["desk.py",package,file]){_ in status="자료 대조 완료 · checked.json 확인"}}}.disabled(package.isEmpty)
                    Button("승인 큐시트로 효과음 출력"){renderSound()}.disabled(package.isEmpty || fx.isEmpty)
                    soundTools
                    Text("04   검수 시간").font(.headline)
                    HStack{Text(String(format:"%02d:%02d",seconds/60,seconds%60)).monospacedDigit();Button(recording ? "일시정지":"기록 시작"){recording.toggle()}.disabled(rows.isEmpty)}
                    Text("창 활성 시간만 기록 · 휴식 시 일시정지").font(.caption).foregroundStyle(.secondary)
                    Spacer()
                }.padding(.trailing,6)
        }.frame(width:256)
    }
    @ViewBuilder var soundTools: some View {
                    Text("03   가이드 효과음 · 분리 WAV").font(.headline)
                    HStack{Button("큐 추출"){guide(false)};Button("승인분 출력"){guide(true)}}.disabled(package.isEmpty)
                    Text("두 단계에 같은 파일을 사용하세요.").font(.caption)
                    Button("기술 검수 보고서 저장"){
                        guard let dir=choose(true) else{return}
                        let dest=child(dir,"Review-"+UUID().uuidString+".json")
                        task(["checkout.py",package,dest]){data in status=(String(data:data,encoding:.utf8) ?? "")+" · "+dest}
                    }.disabled(package.isEmpty)
    }
    var body:some View {
        VStack(alignment:.leading,spacing:14){
            HStack {
                Image(systemName:"waveform.circle.fill").font(.largeTitle).foregroundStyle(.mint)
                Text("Director Studio").font(.title2.bold())
                Spacer()
                Menu("연출"){
                    Toggle("분리된 대사 트랙 확인",isOn:$dryTrack)
                    Button("내 검토 폴더 학습 · 현재 설정에 추가"){learnReview()}
                    Button("프로그램 디자인·개인 설정 선택"){if let file=choose(){seriesLock=file}}
                    Button("개인 설정 해제 · 디자인 자동 선택"){seriesLock=""}
                    Button("검토 이어가기"){if let dir=choose(true){player.pause();reviewPath=dir;reviewing=true}}
                    Button("다른 분석 폴더로 실행"){if let dir=choose(true){launchReview(dir)}}
                }
                Button("원클릭 연출"){if !package.isEmpty{launchReview(package)}else if let dir=choose(true){launchReview(dir)}}.keyboardShortcut("j",modifiers:[.command])
                Button("시작 안내"){NSWorkspace.shared.open(root.appendingPathComponent("START.html"))}
                Button("시간 측정"){NSWorkspace.shared.open(root.appendingPathComponent("sessions.html"))}
                Button("결과 불러오기"){if let dir=choose(true){load(dir)}}
                Button("Premiere 27 패널 위치"){NSWorkspace.shared.activateFileViewerSelecting([root.appendingPathComponent("Director27.ccx")])}
            }
            Divider()
            HStack(alignment:.top,spacing:20){
                sideBar

                VStack(alignment:.leading){
                    ReviewMovie(player:player).aspectRatio(16/9,contentMode:.fit).background(.black)
                    HStack{TextField("자막 검색",text:$query);Toggle("경고만",isOn:$flagOnly);Text("\(filtered.count) / \(rows.count)").monospacedDigit()}
                    ScrollView { LazyVStack(alignment:.leading,spacing:3){ ForEach(filtered){c in
                        Button{selected=c.id; player.seek(to:CMTime(seconds:c.seconds,preferredTimescale:30000),toleranceBefore:.zero,toleranceAfter:.zero)} label:{
                        HStack{Text(String(format:"%02d:%02d",Int(c.seconds)/60,Int(c.seconds)%60)).monospacedDigit().foregroundStyle(c.flag ? Color.orange : Color.mint);Text(c.speaker ?? "").foregroundStyle(.secondary);Text(c.text).lineLimit(1)}
                        .padding(4).frame(maxWidth:.infinity,alignment:.leading).background(selected==c.id ? Color.mint.opacity(0.18):Color.clear).contentShape(Rectangle())
                        }.buttonStyle(.plain)
                    }}}
                    if let i=rows.firstIndex(where:{$0.id==selected}){
                        HStack{
                            Text(rows[i].speaker ?? "미확인")
                            if let t=rows[i].situation,!t.isEmpty{Text("상황 제안 · "+t).foregroundStyle(.secondary)}
                            if let d=rows[i].proposal{Button("디자인 추천 \(d) 적용"){rows[i].design=d}}
                        }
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
        }.padding(22).frame(minWidth:860,minHeight:850).disabled(busy).tint(.mint).preferredColorScheme(.dark)
        .onReceive(Timer.publish(every:1,on:.main,in:.common).autoconnect()){_ in if recording && NSApp.isActive {seconds+=1}}
        .sheet(isPresented:$reviewing){VotePanel(path:reviewPath,open:$reviewing).id(reviewPath)}
        .onAppear{
            let env=ProcessInfo.processInfo.environment
            if let path=env["DIRECTOR_REVIEW_SOURCE"] {dryTrack=env["DIRECTOR_DRY_TRACK"]=="1";launchReview(path)}
            else if let path=env["DIRECTOR_PACKAGE"] {load(path)}
        }
    }
}
@main struct Desktop {
    static func main(){
        umask(0o077)
        let app=NSApplication.shared
        app.setActivationPolicy(.regular)
        let window=NSWindow(contentRect:NSRect(x:0,y:0,width:930,height:1110),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title="Director Studio 10"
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
