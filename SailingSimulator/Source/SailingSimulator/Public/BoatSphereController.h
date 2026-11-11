// Link between the yacht and the spherical walking simulator (VirtuSphere).

#pragma once

#include "CoreMinimal.h"
#include "AVirtuSphereController.h"
#include "BoatSphereController.generated.h"

class ASailingBoat_v2;
class ASailingSimulationManager;

/**
 * Sends the tilt of the deck (heel caused by wind and sails, movement caused by waves) to the sphere and
 * moves the player over the deck when the participant walks. The speed and the turning of the yacht are
 * not sent ("Wizja Systemu" 4.1). While the scenario is not running the sphere is told to stand still.
 */
UCLASS()
class SAILINGSIMULATOR_API ABoatSphereController : public AVirtuSphereController
{
	GENERATED_BODY()

public:
	ABoatSphereController();
	virtual void Tick(float DeltaTime) override;

	/** Address of the VirtuSphere server or emulator (a numeric IP address). */
	UPROPERTY(EditAnywhere, Category = "Sphere|Connection")
	FString SphereHost = TEXT("127.0.0.1");

	UPROPERTY(EditAnywhere, Category = "Sphere|Connection", meta = (ClampMin = "1", ClampMax = "65535"))
	int32 SpherePort = 4445;

	/** Try to connect when the level starts. The operator can try again later with the C key. */
	UPROPERTY(EditAnywhere, Category = "Sphere|Connection")
	bool bConnectOnBeginPlay = true;

	/** How many times per second the sphere reports the walking of the participant. */
	UPROPERTY(EditAnywhere, Category = "Sphere|Connection", meta = (ClampMin = "1", ClampMax = "120"))
	int32 PoseUpdateRate = 30;

	/** Tilt of the deck (degrees) that produces the strongest movement of the sphere. */
	UPROPERTY(EditAnywhere, Category = "Sphere|Motion", meta = (ClampMin = "1.0", ClampMax = "89.0"))
	float FullScaleTiltDeg = 30.0f;

	/** Overall strength of the sphere movement (1 = full scale at FullScaleTiltDeg). */
	UPROPERTY(EditAnywhere, Category = "Sphere|Motion", meta = (ClampMin = "0.0", ClampMax = "4.0"))
	float SphereGain = 1.0f;

	/** Calibration of the sphere axes. By default X is "ahead of the participant" and Y is "to the right". */
	UPROPERTY(EditAnywhere, Category = "Sphere|Motion")
	bool bSwapSphereAxes = false;

	UPROPERTY(EditAnywhere, Category = "Sphere|Motion")
	bool bInvertSphereX = false;

	UPROPERTY(EditAnywhere, Category = "Sphere|Motion")
	bool bInvertSphereY = false;

	/** Walking inside the sphere moves the player over the deck. */
	UPROPERTY(EditAnywhere, Category = "Sphere|Walking")
	bool bWalkOnDeck = true;

	/** Speed on deck in cm/s for a walking speed of 1 reported by the sphere. */
	UPROPERTY(EditAnywhere, Category = "Sphere|Walking", meta = (ClampMin = "0.0"))
	float WalkSpeedScale = 100.0f;

	/** Checks that the server answers and connects. Safe to call when nothing is listening. */
	UFUNCTION(BlueprintCallable, Category = "Sphere|Connection")
	void RequestConnect();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	virtual void OnConnected_Implementation() override;
	virtual void OnDisconnected_Implementation() override;
	virtual void OnSpherePose_Implementation(FSpherePoseEvent event) override;

private:
	UPROPERTY(Transient)
	TObjectPtr<ASailingBoat_v2> BoatRef = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<ASailingSimulationManager> Manager = nullptr;

	bool bPoseUpdatesRequested = false;
	bool bServerMissingReported = false;

	/** Walking velocity last reported by the sphere, in the frame of the participant (X ahead, Y right). */
	FVector WalkVelocity = FVector::ZeroVector;

	float LastSentX = 0.0f;
	float LastSentY = 0.0f;

	void ResolveReferences();
	void SendBoatDataToSphere();
	void ApplyWalking(float DeltaTime);
	void ShowStatus();

	/** True when something accepts TCP connections at the address. Never blocks longer than TimeoutSeconds. */
	static bool IsServerListening(const FString& Host, int32 Port, float TimeoutSeconds);
};
