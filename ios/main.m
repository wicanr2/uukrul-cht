// SPDX-License-Identifier: LicenseRef-RRSAL-1.0
// iPhone 與 iPad 的外殼（docs/spec/022）。資源與遊戲都在 Go 端，這裡只轉送觸控與生命週期，並處理找不到原版的時候。
#import <UIKit/UIKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <Uukrul/Mobile.objc.h>
#import <Uukrul/MobileEbitenViewController.h>

/// 遊戲畫面。觸控直接交給 Go 端，不經過 Ebitengine：它只回報更新當下按著的手指，更新慢的時候，很快的一下會漏掉。
@interface GameController : MobileEbitenViewController
@end

@implementation GameController

- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.multipleTouchEnabled = YES;
}

- (void)send:(NSSet<UITouch *> *)touches down:(BOOL)down {
    for (UITouch *touch in touches) {
        CGPoint at = [touch locationInView:self.view];
        MobileTouch((long)(__bridge void *)touch, down, at.x, at.y);
    }
}

- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self send:touches down:YES];
}

- (void)touchesMoved:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self send:touches down:YES];
}

- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self send:touches down:NO];
}

- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self send:touches down:NO];
}

@end

/// 最外層：把遊戲放在安全區域裡，外面留黑；開不起來時蓋上說明。
@interface ShellController : UIViewController <UIDocumentPickerDelegate>
- (void)enter;
- (void)leave;
@end

@implementation ShellController {
    GameController *_game;
    UIView *_panel;
    UILabel *_text;
}

static NSURL *documents(void) {
    return [NSFileManager.defaultManager URLsForDirectory:NSDocumentDirectory inDomains:NSUserDomainMask].firstObject;
}

- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = UIColor.blackColor;
    // Ebitengine 用 view.frame 排它自己的子畫面，連原點也算進去，所以外面多包一層，讓遊戲的原點是 (0, 0)。
    UIView *frame = [self fill:[UIView new]];
    frame.accessibilityIdentifier = @"遊戲"; // 模擬器測試用它找遊戲的範圍
    _game = [GameController new];
    [self addChildViewController:_game];
    _game.view.frame = frame.bounds;
    _game.view.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
    [frame addSubview:_game.view];
    [_game didMoveToParentViewController:self];
    [self buildPanel];
    __weak ShellController *weak = self;
    [NSTimer scheduledTimerWithTimeInterval:0.5 repeats:YES block:^(NSTimer *timer) {
        [weak refresh];
    }];
}

/// 加一個填滿安全區域的子畫面。
- (UIView *)fill:(UIView *)view {
    view.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:view];
    UILayoutGuide *safe = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [view.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor], [view.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor],
        [view.topAnchor constraintEqualToAnchor:safe.topAnchor], [view.bottomAnchor constraintEqualToAnchor:safe.bottomAnchor]
    ]];
    return view;
}

- (UIButton *)button:(NSString *)name action:(SEL)action {
    UIButtonConfiguration *look = [UIButtonConfiguration filledButtonConfiguration];
    look.title = MobileSay(name);
    UIButton *button = [UIButton buttonWithConfiguration:look primaryAction:nil];
    button.accessibilityIdentifier = name;
    [button addTarget:self action:action forControlEvents:UIControlEventTouchUpInside];
    [button.heightAnchor constraintGreaterThanOrEqualToConstant:48].active = YES;
    return button;
}

- (void)buildPanel {
    _panel = [self fill:[UIView new]];
    _panel.backgroundColor = UIColor.blackColor;
    _panel.hidden = YES;
    _text = [UILabel new];
    _text.accessibilityIdentifier = @"說明";
    _text.textColor = UIColor.whiteColor;
    _text.font = [UIFont systemFontOfSize:17];
    _text.numberOfLines = 0;
    UIStackView *buttons = [[UIStackView alloc] initWithArrangedSubviews:@[
        [self button:@"選擇 zip" action:@selector(pick)], [self button:@"再試一次" action:@selector(again)]
    ]];
    buttons.spacing = 16;
    buttons.distribution = UIStackViewDistributionFillEqually;
    UIStackView *all = [[UIStackView alloc] initWithArrangedSubviews:@[_text, buttons]];
    all.axis = UILayoutConstraintAxisVertical;
    all.spacing = 24;
    all.translatesAutoresizingMaskIntoConstraints = NO;
    [_panel addSubview:all];
    NSLayoutConstraint *wide = [all.widthAnchor constraintEqualToConstant:560];
    wide.priority = UILayoutPriorityDefaultHigh;
    [NSLayoutConstraint activateConstraints:@[
        wide, [all.widthAnchor constraintLessThanOrEqualToAnchor:_panel.widthAnchor constant:-32],
        [all.centerXAnchor constraintEqualToAnchor:_panel.centerXAnchor], [all.centerYAnchor constraintEqualToAnchor:_panel.centerYAnchor]
    ]];
}

- (void)refresh {
    NSString *problem = MobileProblem();
    if (UIDevice.currentDevice.userInterfaceIdiom == UIUserInterfaceIdiomPad) { // 「檔案」App 裡的名稱是「我的 iPad」
        problem = [problem stringByReplacingOccurrencesOfString:@"iPhone" withString:@"iPad"];
    }
    _panel.hidden = problem.length == 0;
    if (![_text.text isEqualToString:problem]) {
        _text.text = problem;
    }
}

- (void)again {
    MobileRetry();
}

- (void)pick {
    UIDocumentPickerViewController *picker = [[UIDocumentPickerViewController alloc] initForOpeningContentTypes:@[UTTypeZIP] asCopy:YES];
    picker.delegate = self;
    [self presentViewController:picker animated:YES completion:nil];
}

/// 系統給的是暫存的副本。固定用同一個檔名，重選時只會蓋掉上次選的，不會動到玩家自己放的檔案。
- (void)documentPicker:(UIDocumentPickerViewController *)controller didPickDocumentsAtURLs:(NSArray<NSURL *> *)urls {
    NSURL *to = [documents() URLByAppendingPathComponent:@"original.zip"];
    NSFileManager *files = NSFileManager.defaultManager;
    [files removeItemAtURL:to error:nil];
    NSError *error = nil;
    if (urls.firstObject == nil || ![files copyItemAtURL:urls.firstObject toURL:to error:&error]) {
        NSLog(@"uukrul：複製不了選到的檔案：%@", error);
    }
    MobileRetry();
}

- (void)enter {
    [_game resumeGame];
    MobileRetry(); // 玩家可能剛用「檔案」App 放好原版
}

- (void)leave {
    MobilePause(); // 先存快照，之後系統隨時可能收掉程式
    [_game suspendGame];
}

- (UIInterfaceOrientationMask)supportedInterfaceOrientations {
    return UIInterfaceOrientationMaskLandscape;
}

- (BOOL)prefersStatusBarHidden {
    return YES;
}

/// 方向盤靠近下緣，往上滑時先當成遊戲的操作，再滑一次才回主畫面。
- (UIRectEdge)preferredScreenEdgesDeferringSystemGestures {
    return UIRectEdgeBottom;
}

@end

@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property(nonatomic, strong) UIWindow *window;
@end

@implementation AppDelegate {
    ShellController *_shell;
}

- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    NSURL *support = [NSFileManager.defaultManager URLsForDirectory:NSApplicationSupportDirectory inDomains:NSUserDomainMask].firstObject;
    NSString *build = [NSBundle.mainBundle objectForInfoDictionaryKey:@"UukrulBuild"];
    MobileStartIn(NSBundle.mainBundle.bundlePath, documents().path, support.path, NSLocale.preferredLanguages.firstObject, build);
    _shell = [ShellController new];
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController = _shell;
    [self.window makeKeyAndVisible];
    application.idleTimerDisabled = YES;
    return YES;
}

- (void)applicationWillResignActive:(UIApplication *)application {
    [_shell leave];
}

- (void)applicationDidBecomeActive:(UIApplication *)application {
    [_shell enter];
}

@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(AppDelegate.class));
    }
}
